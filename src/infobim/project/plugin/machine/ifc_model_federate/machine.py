from pathlib import Path
from typing import Any, ClassVar, Optional, Set, Tuple, Type

from ontobdc.cli.adapter.logger import NullLogRepository
from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.cli.domain.port.logger import LogRepositoryPort
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.shared.adapter.capability import CapabilityExecutor
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.adapter.loader import CapabilityLoader
from ontobdc.shared.adapter.statechart import StatechartLocator
from ontobdc.shared.adapter.worker import StateWorkerAdapter
from ontobdc.shared.domain.port.capability import CapabilityPort

from infobim.ifc.adapter.readonly_model import IfcReadonlyModel
from infobim.project.plugin.machine.ifc_model_federate.port import (
    IfcModelFederateProcessStatePort,
    IfcModelFederateStateTransitionHandlerPort,
)
from infobim.project.plugin.machine.ifc_model_federate.state import IfcModelFederateProcessState


class IfcModelFederateStateTransitionHandler(IfcModelFederateStateTransitionHandlerPort):
    """
    Drives the federation of every element of an IFC model of a project.

    Nothing of the federation is kept between runs, so the machine always starts
    from the beginning and a state is reached only by having just
    performed it. Each state's capability is resolved by id through the
    CapabilityLoader, never imported concretely.
    """

    CAPABILITY_ID_PREFIX: ClassVar[str] = (
        "org.infobim.project.plugin.capability.transformation.target."
    )
    CAPABILITY_ROOT_PACKAGES: ClassVar[Tuple[str, ...]] = ("infobim",)
    STATECHART_PACKAGE: ClassVar[str] = "infobim.project.plugin.machine.ifc_model_federate"
    STATECHART_FILE: ClassVar[str] = "standard_ifc_model_federate.yaml"
    STATE_CONTEXT_NAME: ClassVar[str] = "IfcModelFederateProcessStatePort"

    def __init__(
        self,
        context: CliContextPort,
        logger: Optional[LogRepositoryPort] = None,
    ) -> None:
        self._context: CliContextPort = context
        self._logger: LogRepositoryPort = logger or NullLogRepository()
        self._active_state: IfcModelFederateProcessStatePort = IfcModelFederateProcessState.UNDEFINED
        self._performed: Set[IfcModelFederateProcessStatePort] = set()

    @property
    def current_state(self) -> IfcModelFederateProcessStatePort:
        return self._active_state

    def can_transit_to(self, to_state: IfcModelFederateProcessStatePort) -> bool:
        return to_state not in self._performed

    def perform_state_transition(self, to_state: IfcModelFederateProcessStatePort) -> None:
        self._logger.log_info(
            f"InfoBIM IFC model federate transition: "
            f"{self.current_state.value} -> {to_state.value}",
        )
        capability_id: str = f"{self.CAPABILITY_ID_PREFIX}{to_state.value.strip('_')}"
        capability_type: Optional[Type[CapabilityPort]] = CapabilityLoader(
            root_packages=self.CAPABILITY_ROOT_PACKAGES
        ).get(capability_id)
        if capability_type is None:
            raise ValueError(
                f"InfoBIM IFC model federate capability not found for state: "
                f"{to_state.value} (id: {capability_id})"
            )

        CapabilityExecutor.execute(capability_type(), self._context)
        self._performed.add(to_state)

    def validate_state_transition(
        self,
        from_state: IfcModelFederateProcessStatePort,
        to_state: IfcModelFederateProcessStatePort,
    ) -> bool:
        return from_state != to_state and to_state in self._performed

    def bind_active_state(self, state: IfcModelFederateProcessStatePort) -> None:
        self._active_state = state

    def execute(self) -> CommandResponse:
        with IfcReadonlyModel.reading():
            return self._execute()

    def _execute(self) -> CommandResponse:
        worker: StateWorkerAdapter = StateWorkerAdapter(
            state_adapter=IfcModelFederateProcessState,
            state_context_name=self.STATE_CONTEXT_NAME,
            handler=self,
            logger=self._logger,
            statechart_file_path=StatechartLocator.locate(
                self.STATECHART_PACKAGE,
                self.STATECHART_FILE,
            ),
        )
        worker.work()

        project_path: Path = Path(RequiredParameter.of(self._context, "container_path")).expanduser().resolve()
        model_path: str = str(RequiredParameter.of(self._context, "ifc_model_path"))
        federated: Any = self._context.get_parameter_value("ifc_model_elements_federated")
        if not isinstance(federated, list):
            raise ValueError("The state that federates the elements of the model did not say which it federated.")

        return CommandResponse(
            title="IFC Model Federation",
            description=f"{len(federated)} element(s) of the model {Path(model_path).name} were federated in the project «{project_path.name}».",
            content={"ifc_model_path": model_path, "federated": federated},
        )
