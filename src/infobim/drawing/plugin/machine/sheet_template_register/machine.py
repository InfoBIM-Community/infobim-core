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

from infobim.drawing.plugin.machine.sheet_template_register.port import (
    SheetTemplateRegisterProcessStatePort,
    SheetTemplateRegisterStateEvaluatorPort,
    SheetTemplateRegisterStateTransitionHandlerPort,
)
from infobim.drawing.plugin.machine.sheet_template_register.state import SheetTemplateRegisterProcessState


class SheetTemplateRegisterStateEvaluatorAdapter(SheetTemplateRegisterStateEvaluatorPort):
    """
    Every run starts from the beginning: nothing of an earlier run is reused.
    """

    def evaluate(self, context: CliContextPort) -> SheetTemplateRegisterProcessStatePort:
        return SheetTemplateRegisterProcessState.UNDEFINED


class SheetTemplateRegisterStateTransitionHandler(SheetTemplateRegisterStateTransitionHandlerPort):
    """
    Drives the Register a DXF sheet template as an entity of the project. statechart. The state's capability is resolved by
    id through the CapabilityLoader rather than imported concretely.
    """

    _CAPABILITY_IDS: ClassVar[Dict[SheetTemplateRegisterProcessStatePort, str]] = {
        SheetTemplateRegisterProcessState.SHEET_TEMPLATE_ONTOLOGY_READY: (
            "org.infobim.drawing.plugin.capability.transformation.target.sheet_template_ontology_ready"
        ),
        SheetTemplateRegisterProcessState.SHEET_TEMPLATE_DATASET_READY: (
            "org.infobim.drawing.plugin.capability.transformation.target.sheet_template_dataset_ready"
        ),
        SheetTemplateRegisterProcessState.SHEET_TEMPLATE_WRITTEN: (
            "org.infobim.drawing.plugin.capability.transformation.target.sheet_template_written"
        ),
    }
    CAPABILITY_ROOT_PACKAGES: ClassVar[Tuple[str, ...]] = ("infobim",)

    STATECHART_PACKAGE: ClassVar[str] = "infobim.drawing.plugin.machine.sheet_template_register"
    STATECHART_FILE: ClassVar[str] = "standard_sheet_template_register.yaml"
    STATE_CONTEXT_NAME: ClassVar[str] = "SheetTemplateRegisterProcessStatePort"

    def __init__(
        self,
        context: CliContextPort,
        logger: Optional[LogRepositoryPort] = None,
    ) -> None:
        self._context: CliContextPort = context
        self._logger: LogRepositoryPort = logger or NullLogRepository()
        self._state_evaluator: SheetTemplateRegisterStateEvaluatorPort = (
            SheetTemplateRegisterStateEvaluatorAdapter()
        )
        self._active_state: Optional[SheetTemplateRegisterProcessStatePort] = None
        self._last_performed_state: Optional[SheetTemplateRegisterProcessStatePort] = None
        self._result: Dict[str, Any] = {}

    @property
    def current_state(self) -> SheetTemplateRegisterProcessStatePort:
        if self._active_state is not None:
            return self._active_state

        return self._state_evaluator.evaluate(self._context)

    def can_transit_to(self, to_state: SheetTemplateRegisterProcessStatePort) -> bool:
        return self.current_state != to_state

    def perform_state_transition(
        self,
        to_state: SheetTemplateRegisterProcessStatePort,
    ) -> None:
        if to_state not in self._CAPABILITY_IDS:
            raise ValueError(
                f"InfoBIM Sheet Template Registration capability id not declared for state: {to_state.value}"
            )

        capability_id: str = self._CAPABILITY_IDS[to_state]
        capability_type: Optional[Type[CapabilityPort]] = CapabilityLoader(
            root_packages=self.CAPABILITY_ROOT_PACKAGES
        ).get(capability_id)
        if capability_type is None:
            raise ValueError(
                f"InfoBIM Sheet Template Registration capability not found for state: {to_state.value} "
                f"(id: {capability_id})"
            )

        self._logger.log_info(
            f"InfoBIM Sheet Template Registration transition: {self.current_state.value} -> {to_state.value}",
        )
        self._result = CapabilityExecutor.execute(
            capability_type(),
            self._context,
            StrategyParamResolver(ResolverLoader()),
        )
        self._last_performed_state = to_state

    def validate_state_transition(
        self,
        from_state: SheetTemplateRegisterProcessStatePort,
        to_state: SheetTemplateRegisterProcessStatePort,
    ) -> bool:
        if from_state == to_state:
            return False

        return self._last_performed_state == to_state

    def bind_active_state(self, state: SheetTemplateRegisterProcessStatePort) -> None:
        self._active_state = state

    def execute(self) -> Dict[str, Any]:
        worker: StateWorkerAdapter = StateWorkerAdapter(
            state_adapter=SheetTemplateRegisterProcessState,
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
