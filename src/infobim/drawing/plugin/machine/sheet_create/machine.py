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

from infobim.drawing.plugin.machine.sheet_create.port import (
    SheetCreateProcessStatePort,
    SheetCreateStateEvaluatorPort,
    SheetCreateStateTransitionHandlerPort,
)
from infobim.drawing.plugin.machine.sheet_create.state import SheetCreateProcessState


class SheetCreateStateEvaluatorAdapter(SheetCreateStateEvaluatorPort):
    """
    Every run starts from the beginning: nothing of an earlier run is reused.
    """

    def evaluate(self, context: CliContextPort) -> SheetCreateProcessStatePort:
        return SheetCreateProcessState.UNDEFINED


class SheetCreateStateTransitionHandler(SheetCreateStateTransitionHandlerPort):
    """
    Drives the Create a drawing sheet in the federated IFC from a sheet template. statechart. The state's capability is resolved by
    id through the CapabilityLoader rather than imported concretely.
    """

    _CAPABILITY_IDS: ClassVar[Dict[SheetCreateProcessStatePort, str]] = {
        SheetCreateProcessState.SHEET_FILE_WRITTEN: (
            "org.infobim.drawing.plugin.capability.transformation.target.sheet_file_written"
        ),
        SheetCreateProcessState.SHEET_INDEXED: (
            "org.infobim.drawing.plugin.capability.transformation.target.sheet_indexed"
        ),
    }
    CAPABILITY_ROOT_PACKAGES: ClassVar[Tuple[str, ...]] = ("infobim",)

    STATECHART_PACKAGE: ClassVar[str] = "infobim.drawing.plugin.machine.sheet_create"
    STATECHART_FILE: ClassVar[str] = "standard_sheet_create.yaml"
    STATE_CONTEXT_NAME: ClassVar[str] = "SheetCreateProcessStatePort"

    def __init__(
        self,
        context: CliContextPort,
        logger: Optional[LogRepositoryPort] = None,
    ) -> None:
        self._context: CliContextPort = context
        self._logger: LogRepositoryPort = logger or NullLogRepository()
        self._state_evaluator: SheetCreateStateEvaluatorPort = (
            SheetCreateStateEvaluatorAdapter()
        )
        self._active_state: Optional[SheetCreateProcessStatePort] = None
        self._last_performed_state: Optional[SheetCreateProcessStatePort] = None
        self._result: Dict[str, Any] = {}

    @property
    def current_state(self) -> SheetCreateProcessStatePort:
        if self._active_state is not None:
            return self._active_state

        return self._state_evaluator.evaluate(self._context)

    def can_transit_to(self, to_state: SheetCreateProcessStatePort) -> bool:
        return self.current_state != to_state

    def perform_state_transition(
        self,
        to_state: SheetCreateProcessStatePort,
    ) -> None:
        if to_state not in self._CAPABILITY_IDS:
            raise ValueError(
                f"InfoBIM Drawing Sheet Creation capability id not declared for state: {to_state.value}"
            )

        capability_id: str = self._CAPABILITY_IDS[to_state]
        capability_type: Optional[Type[CapabilityPort]] = CapabilityLoader(
            root_packages=self.CAPABILITY_ROOT_PACKAGES
        ).get(capability_id)
        if capability_type is None:
            raise ValueError(
                f"InfoBIM Drawing Sheet Creation capability not found for state: {to_state.value} "
                f"(id: {capability_id})"
            )

        self._logger.log_info(
            f"InfoBIM Drawing Sheet Creation transition: {self.current_state.value} -> {to_state.value}",
        )
        self._result = CapabilityExecutor.execute(
            capability_type(),
            self._context,
            StrategyParamResolver(ResolverLoader()),
        )
        self._last_performed_state = to_state

    def validate_state_transition(
        self,
        from_state: SheetCreateProcessStatePort,
        to_state: SheetCreateProcessStatePort,
    ) -> bool:
        if from_state == to_state:
            return False

        return self._last_performed_state == to_state

    def bind_active_state(self, state: SheetCreateProcessStatePort) -> None:
        self._active_state = state

    def execute(self) -> Dict[str, Any]:
        worker: StateWorkerAdapter = StateWorkerAdapter(
            state_adapter=SheetCreateProcessState,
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
