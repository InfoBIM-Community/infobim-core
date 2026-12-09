from typing import Any, ClassVar, Dict, List, Optional, Set, Tuple, Type

from ontobdc.cli.adapter.logger import NullLogRepository
from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.cli.domain.port.logger import LogRepositoryPort
from ontobdc.cli.domain.response.command import CommandResponse, HealthCheckCommandResponse
from ontobdc.shared.adapter.capability import CapabilityExecutor
from ontobdc.shared.adapter.loader import CapabilityLoader
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.adapter.statechart import StatechartLocator
from ontobdc.shared.adapter.worker import StateWorkerAdapter
from ontobdc.shared.domain.port.capability import CapabilityPort

from infobim.ifc.plugin.machine.ifc_model_health.port import (
    IfcModelHealthProcessStatePort,
    IfcModelHealthStateTransitionHandlerPort,
)
from infobim.ifc.plugin.machine.ifc_model_health.state import IfcModelHealthProcessState


class IfcModelHealthStateTransitionHandler(IfcModelHealthStateTransitionHandlerPort):
    """
    Drives the validation of an IFC model of a project.

    Nothing of the validation is kept between runs, so the machine always starts from the beginning and a state is reached
    only by having just performed it. Each state's capability is resolved by id through the CapabilityLoader.
    """

    CAPABILITY_ID_PREFIX: ClassVar[str] = "org.infobim.ifc.plugin.capability.transformation.target."
    CAPABILITY_ROOT_PACKAGES: ClassVar[Tuple[str, ...]] = ("infobim",)
    STATECHART_PACKAGE: ClassVar[str] = "infobim.ifc.plugin.machine.ifc_model_health"
    STATECHART_FILE: ClassVar[str] = "standard_ifc_model_health.yaml"
    STATE_CONTEXT_NAME: ClassVar[str] = "IfcModelHealthProcessStatePort"

    def __init__(self, context: CliContextPort, logger: Optional[LogRepositoryPort] = None) -> None:
        self._context: CliContextPort = context
        self._logger: LogRepositoryPort = logger or NullLogRepository()
        self._active_state: IfcModelHealthProcessStatePort = IfcModelHealthProcessState.UNDEFINED
        self._performed: Set[IfcModelHealthProcessStatePort] = set()

    @property
    def current_state(self) -> IfcModelHealthProcessStatePort:
        return self._active_state

    def can_transit_to(self, to_state: IfcModelHealthProcessStatePort) -> bool:
        return to_state not in self._performed

    def perform_state_transition(self, to_state: IfcModelHealthProcessStatePort) -> None:
        self._logger.log_info(
            f"InfoBIM IFC model health transition: {self.current_state.value} -> {to_state.value}",
        )
        capability_id: str = f"{self.CAPABILITY_ID_PREFIX}{to_state.value.strip('_')}"
        capability_type: Optional[Type[CapabilityPort]] = CapabilityLoader(
            root_packages=self.CAPABILITY_ROOT_PACKAGES
        ).get(capability_id)
        if capability_type is None:
            raise ValueError(
                f"InfoBIM IFC model health capability not found for state: {to_state.value} (id: {capability_id})"
            )

        CapabilityExecutor.execute(capability_type(), self._context)
        self._performed.add(to_state)

    def validate_state_transition(
        self,
        from_state: IfcModelHealthProcessStatePort,
        to_state: IfcModelHealthProcessStatePort,
    ) -> bool:
        return from_state != to_state and to_state in self._performed

    def bind_active_state(self, state: IfcModelHealthProcessStatePort) -> None:
        self._active_state = state

    def execute(self) -> CommandResponse:
        worker: StateWorkerAdapter = StateWorkerAdapter(
            state_adapter=IfcModelHealthProcessState,
            state_context_name=self.STATE_CONTEXT_NAME,
            handler=self,
            logger=self._logger,
            statechart_file_path=StatechartLocator.locate(self.STATECHART_PACKAGE, self.STATECHART_FILE),
        )
        worker.work()

        scope: str = str(RequiredParameter.of(self._context, "ifc_model_scope"))
        checks: Any = self._context.get_parameter_value("ifc_health_results")
        if not isinstance(checks, list):
            raise ValueError("The states that check the IFC model did not say what they found.")
        failed: List[Dict[str, Any]] = [check for check in checks if not check["passed"]]
        healthy: bool = not failed

        return HealthCheckCommandResponse(
            title="IFC Health",
            description=(
                f"{scope}: every verification holds."
                if healthy
                else f"{scope}: {len(failed)} of {len(checks)} verifications did not hold."
            ),
            content={"healthy": healthy, "models": [scope], "checks": checks},
            severity="SUCCESS" if healthy else "ERROR",
        )
