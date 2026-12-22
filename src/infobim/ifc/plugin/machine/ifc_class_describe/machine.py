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

from infobim.ifc.plugin.machine.ifc_class_describe.port import (
    IfcClassDescribeProcessStatePort,
    IfcClassDescribeStateTransitionHandlerPort,
)
from infobim.ifc.plugin.machine.ifc_class_describe.state import IfcClassDescribeProcessState


class IfcClassDescribeStateTransitionHandler(IfcClassDescribeStateTransitionHandlerPort):
    """
    Drives the description of an IFC class (``ifc_class``) in a schema (``ifc_schema``), both in the context.

    Nothing is kept between runs, so the machine always starts from the beginning and a state is reached only by having just performed it. Each state's
    capability is resolved by id through the CapabilityLoader, never imported concretely.
    """

    CAPABILITY_ID_PREFIX: ClassVar[str] = "org.infobim.ifc.plugin.capability.transformation.target."
    CAPABILITY_ROOT_PACKAGES: ClassVar[Tuple[str, ...]] = ("infobim",)
    STATECHART_PACKAGE: ClassVar[str] = "infobim.ifc.plugin.machine.ifc_class_describe"
    STATECHART_FILE: ClassVar[str] = "standard_ifc_class_describe.yaml"
    STATE_CONTEXT_NAME: ClassVar[str] = "IfcClassDescribeProcessStatePort"

    def __init__(
        self,
        context: CliContextPort,
        logger: Optional[LogRepositoryPort] = None,
    ) -> None:
        self._context: CliContextPort = context
        self._logger: LogRepositoryPort = logger or NullLogRepository()
        self._active_state: IfcClassDescribeProcessStatePort = IfcClassDescribeProcessState.UNDEFINED
        self._performed: Set[IfcClassDescribeProcessStatePort] = set()

    @property
    def current_state(self) -> IfcClassDescribeProcessStatePort:
        return self._active_state

    def can_transit_to(self, to_state: IfcClassDescribeProcessStatePort) -> bool:
        return to_state not in self._performed

    def perform_state_transition(self, to_state: IfcClassDescribeProcessStatePort) -> None:
        self._logger.log_info(
            f"InfoBIM IFC class describe transition: "
            f"{self.current_state.value} -> {to_state.value}",
        )
        capability_id: str = f"{self.CAPABILITY_ID_PREFIX}{to_state.value.strip('_')}"
        capability_type: Optional[Type[CapabilityPort]] = CapabilityLoader(
            root_packages=self.CAPABILITY_ROOT_PACKAGES
        ).get(capability_id)
        if capability_type is None:
            raise ValueError(
                f"InfoBIM IFC class describe capability not found for state: "
                f"{to_state.value} (id: {capability_id})"
            )

        CapabilityExecutor.execute(capability_type(), self._context)
        self._performed.add(to_state)

    def validate_state_transition(
        self,
        from_state: IfcClassDescribeProcessStatePort,
        to_state: IfcClassDescribeProcessStatePort,
    ) -> bool:
        return from_state != to_state and to_state in self._performed

    def bind_active_state(self, state: IfcClassDescribeProcessStatePort) -> None:
        self._active_state = state

    def execute(self) -> CommandResponse:
        worker: StateWorkerAdapter = StateWorkerAdapter(
            state_adapter=IfcClassDescribeProcessState,
            state_context_name=self.STATE_CONTEXT_NAME,
            handler=self,
            logger=self._logger,
            statechart_file_path=StatechartLocator.locate(
                self.STATECHART_PACKAGE,
                self.STATECHART_FILE,
            ),
        )
        worker.work()

        description: Any = self._context.get_parameter_value("ifc_class_description")
        if not isinstance(description, dict):
            raise ValueError("The state that describes the class did not say what the class is.")
        content: Dict[str, Any] = description

        return CommandResponse(
            title="IFC Class",
            description=(
                f"The class {content['ifc_class']} of {content['schema']}: "
                f"{len(content['attributes'])} attribute(s) and {len(content['property_sets'])} property set(s)."
            ),
            content=content,
        )
