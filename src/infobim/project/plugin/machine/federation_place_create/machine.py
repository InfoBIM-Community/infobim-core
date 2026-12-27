from typing import Any, ClassVar, Dict, Optional, Tuple, Type
from pathlib import Path

from ontobdc.cli.adapter.logger import NullLogRepository
from ontobdc.shared.adapter.loader import CapabilityLoader, ResolverLoader
from ontobdc.shared.adapter.worker import StateWorkerAdapter
from ontobdc.cli.domain.port.logger import LogRepositoryPort
from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.resolver import StrategyParamResolver
from ontobdc.shared.adapter.capability import CapabilityExecutor
from ontobdc.shared.adapter.statechart import StatechartLocator
from ontobdc.shared.domain.port.capability import CapabilityPort

from infobim.project.plugin.machine.federation_place_create.port import (
    FederationPlaceCreateProcessStatePort,
    FederationPlaceCreateStateEvaluatorPort,
    FederationPlaceCreateStateTransitionHandlerPort,
)
from infobim.project.plugin.machine.federation_place_create.state import FederationPlaceCreateProcessState


class FederationPlaceCreateStateEvaluatorAdapter(FederationPlaceCreateStateEvaluatorPort):
    """
    Every run creates a new place: nothing of an earlier run says that one was created.
    """

    def evaluate(self, context: CliContextPort) -> FederationPlaceCreateProcessStatePort:
        return FederationPlaceCreateProcessState.UNDEFINED


class FederationPlaceCreateStateTransitionHandler(FederationPlaceCreateStateTransitionHandlerPort):
    """
    Drives the Place creation statechart. The state's capability is resolved by
    id through the CapabilityLoader rather than imported concretely.
    """

    _CAPABILITY_IDS: ClassVar[Dict[FederationPlaceCreateProcessStatePort, str]] = {
        FederationPlaceCreateProcessState.PLACE_FILE_WRITTEN: (
            "org.infobim.project.plugin.capability.transformation.target.place_file_written"
        ),
        FederationPlaceCreateProcessState.PLACE_INDEXED: (
            "org.infobim.project.plugin.capability.transformation.target.place_indexed"
        ),
    }
    CAPABILITY_ROOT_PACKAGES: ClassVar[Tuple[str, ...]] = ("infobim",)

    STATECHART_PACKAGE: ClassVar[str] = "infobim.project.plugin.machine.federation_place_create"
    STATECHART_FILE: ClassVar[str] = "standard_federation_place_create.yaml"
    STATE_CONTEXT_NAME: ClassVar[str] = "FederationPlaceCreateProcessStatePort"

    def __init__(
        self,
        context: CliContextPort,
        logger: Optional[LogRepositoryPort] = None,
    ) -> None:
        self._context: CliContextPort = context
        self._logger: LogRepositoryPort = logger or NullLogRepository()
        self._state_evaluator: FederationPlaceCreateStateEvaluatorPort = (
            FederationPlaceCreateStateEvaluatorAdapter()
        )
        self._active_state: Optional[FederationPlaceCreateProcessStatePort] = None
        self._last_performed_state: Optional[FederationPlaceCreateProcessStatePort] = None
        self._result: Dict[str, Any] = {}

    @property
    def current_state(self) -> FederationPlaceCreateProcessStatePort:
        if self._active_state is not None:
            return self._active_state

        return self._state_evaluator.evaluate(self._context)

    def can_transit_to(self, to_state: FederationPlaceCreateProcessStatePort) -> bool:
        return self.current_state != to_state

    def perform_state_transition(
        self,
        to_state: FederationPlaceCreateProcessStatePort,
    ) -> None:
        if to_state not in self._CAPABILITY_IDS:
            raise ValueError(
                f"Place creation capability id not declared for state: {to_state.value}"
            )

        capability_id: str = self._CAPABILITY_IDS[to_state]
        capability_type: Optional[Type[CapabilityPort]] = CapabilityLoader(
            root_packages=self.CAPABILITY_ROOT_PACKAGES
        ).get(capability_id)
        if capability_type is None:
            raise ValueError(
                f"Place creation capability not found for state: {to_state.value} "
                f"(id: {capability_id})"
            )

        self._logger.log_info(
            f"Place creation transition: {self.current_state.value} -> {to_state.value}",
        )
        self._result = CapabilityExecutor.execute(
            capability_type(),
            self._context,
            StrategyParamResolver(ResolverLoader()),
        )
        self._last_performed_state = to_state

    def validate_state_transition(
        self,
        from_state: FederationPlaceCreateProcessStatePort,
        to_state: FederationPlaceCreateProcessStatePort,
    ) -> bool:
        if from_state == to_state:
            return False

        return self._last_performed_state == to_state

    def bind_active_state(self, state: FederationPlaceCreateProcessStatePort) -> None:
        self._active_state = state

    def execute(self) -> Dict[str, Any]:
        worker: StateWorkerAdapter = StateWorkerAdapter(
            state_adapter=FederationPlaceCreateProcessState,
            state_context_name=self.STATE_CONTEXT_NAME,
            handler=self,
            logger=self._logger,
            statechart_file_path=self._statechart_file_path(),
        )
        worker.work()
        return dict(self._result)

    def _statechart_file_path(self) -> Path:
        return StatechartLocator.locate(
            self.STATECHART_PACKAGE,
            self.STATECHART_FILE,
        )
