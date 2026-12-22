from typing import Any, ClassVar, Dict, Optional, Set, Tuple, Type

from ontobdc.cli.adapter.logger import NullLogRepository
from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.cli.domain.port.logger import LogRepositoryPort
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.shared.adapter.capability import CapabilityExecutor
from ontobdc.shared.adapter.loader import CapabilityLoader
from ontobdc.shared.adapter.statechart import StatechartLocator
from ontobdc.shared.adapter.worker import StateWorkerAdapter
from ontobdc.shared.domain.port.capability import CapabilityPort

from infobim.project.plugin.machine.federated_columns.port import (
    FederatedColumnsProcessStatePort,
    FederatedColumnsStateTransitionHandlerPort,
)
from infobim.project.plugin.machine.federated_columns.state import FederatedColumnsProcessState


class FederatedColumnsStateTransitionHandler(FederatedColumnsStateTransitionHandlerPort):
    """
    Drives the listing of the columns a table of an IFC class (``ifc_class``) can add, in the project selected by ``container_path``, both in the context.

    Nothing is kept between runs, so the machine always starts from the beginning and a state is reached only by having just performed it. Each state's
    capability is resolved by id through the CapabilityLoader, never imported concretely.
    """

    CAPABILITY_ID_PREFIX: ClassVar[str] = "org.infobim.project.plugin.capability.transformation.target."
    CAPABILITY_ROOT_PACKAGES: ClassVar[Tuple[str, ...]] = ("infobim",)
    STATECHART_PACKAGE: ClassVar[str] = "infobim.project.plugin.machine.federated_columns"
    STATECHART_FILE: ClassVar[str] = "standard_federated_columns.yaml"
    STATE_CONTEXT_NAME: ClassVar[str] = "FederatedColumnsProcessStatePort"

    def __init__(
        self,
        context: CliContextPort,
        logger: Optional[LogRepositoryPort] = None,
    ) -> None:
        self._context: CliContextPort = context
        self._logger: LogRepositoryPort = logger or NullLogRepository()
        self._active_state: FederatedColumnsProcessStatePort = FederatedColumnsProcessState.UNDEFINED
        self._performed: Set[FederatedColumnsProcessStatePort] = set()

    @property
    def current_state(self) -> FederatedColumnsProcessStatePort:
        return self._active_state

    def can_transit_to(self, to_state: FederatedColumnsProcessStatePort) -> bool:
        return to_state not in self._performed

    def perform_state_transition(self, to_state: FederatedColumnsProcessStatePort) -> None:
        self._logger.log_info(
            f"InfoBIM federated columns transition: "
            f"{self.current_state.value} -> {to_state.value}",
        )
        capability_id: str = f"{self.CAPABILITY_ID_PREFIX}{to_state.value.strip('_')}"
        capability_type: Optional[Type[CapabilityPort]] = CapabilityLoader(
            root_packages=self.CAPABILITY_ROOT_PACKAGES
        ).get(capability_id)
        if capability_type is None:
            raise ValueError(
                f"InfoBIM federated columns capability not found for state: "
                f"{to_state.value} (id: {capability_id})"
            )

        CapabilityExecutor.execute(capability_type(), self._context)
        self._performed.add(to_state)

    def validate_state_transition(
        self,
        from_state: FederatedColumnsProcessStatePort,
        to_state: FederatedColumnsProcessStatePort,
    ) -> bool:
        return from_state != to_state and to_state in self._performed

    def bind_active_state(self, state: FederatedColumnsProcessStatePort) -> None:
        self._active_state = state

    def execute(self) -> CommandResponse:
        worker: StateWorkerAdapter = StateWorkerAdapter(
            state_adapter=FederatedColumnsProcessState,
            state_context_name=self.STATE_CONTEXT_NAME,
            handler=self,
            logger=self._logger,
            statechart_file_path=StatechartLocator.locate(
                self.STATECHART_PACKAGE,
                self.STATECHART_FILE,
            ),
        )
        worker.work()

        columns: Any = self._context.get_parameter_value("federated_columns")
        if not isinstance(columns, dict):
            raise ValueError("The state that lists the columns did not say what they are.")
        content: Dict[str, Any] = columns

        return CommandResponse(
            title="Federated Columns",
            description=f"The class {content['ifc_class']} has {len(content['sets'])} property set(s) that can be added as columns.",
            content=content,
        )
