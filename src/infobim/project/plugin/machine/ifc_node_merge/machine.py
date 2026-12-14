from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Set, Tuple, Type

from ontobdc.cli.adapter.logger import NullLogRepository
from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.cli.domain.port.logger import LogRepositoryPort
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.shared.adapter.capability import CapabilityExecutor
from ontobdc.shared.adapter.loader import CapabilityLoader
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.adapter.statechart import StatechartLocator
from ontobdc.shared.adapter.worker import StateWorkerAdapter
from ontobdc.shared.domain.port.capability import CapabilityPort

from infobim.project.plugin.machine.ifc_node_merge.port import (
    IfcNodeMergeProcessStatePort,
    IfcNodeMergeStateTransitionHandlerPort,
)
from infobim.project.plugin.machine.ifc_node_merge.scope import IfcNodeMergeScope
from infobim.project.plugin.machine.ifc_node_merge.state import IfcNodeMergeProcessState


class IfcNodeMergeStateTransitionHandler(IfcNodeMergeStateTransitionHandlerPort):
    """
    Drives the joining of the federated elements of a scope of a project: those under a node of its spatial hierarchy, those the node
    is the last place of, or those that are in no place, with only the ones of one IFC class when it is asked (``IfcNodeMergeScope``).

    Nothing of the federation is kept between runs, so the machine always
    starts from the beginning and a state is reached only by having just
    performed it. Each state's capability is resolved by id through the
    CapabilityLoader, never imported concretely.
    """

    CAPABILITY_ID_PREFIX: ClassVar[str] = (
        "org.infobim.project.plugin.capability.transformation.target."
    )
    CAPABILITY_ROOT_PACKAGES: ClassVar[Tuple[str, ...]] = ("infobim",)
    STATECHART_PACKAGE: ClassVar[str] = "infobim.project.plugin.machine.ifc_node_merge"
    STATECHART_FILE: ClassVar[str] = "standard_ifc_node_merge.yaml"
    STATE_CONTEXT_NAME: ClassVar[str] = "IfcNodeMergeProcessStatePort"

    def __init__(
        self,
        context: CliContextPort,
        logger: Optional[LogRepositoryPort] = None,
    ) -> None:
        self._context: CliContextPort = context
        self._logger: LogRepositoryPort = logger or NullLogRepository()
        self._active_state: IfcNodeMergeProcessStatePort = IfcNodeMergeProcessState.UNDEFINED
        self._performed: Set[IfcNodeMergeProcessStatePort] = set()

    @property
    def current_state(self) -> IfcNodeMergeProcessStatePort:
        return self._active_state

    def can_transit_to(self, to_state: IfcNodeMergeProcessStatePort) -> bool:
        return to_state not in self._performed

    def perform_state_transition(self, to_state: IfcNodeMergeProcessStatePort) -> None:
        self._logger.log_info(
            f"InfoBIM IFC node merge transition: "
            f"{self.current_state.value} -> {to_state.value}",
        )
        capability_id: str = f"{self.CAPABILITY_ID_PREFIX}{to_state.value.strip('_')}"
        capability_type: Optional[Type[CapabilityPort]] = CapabilityLoader(
            root_packages=self.CAPABILITY_ROOT_PACKAGES
        ).get(capability_id)
        if capability_type is None:
            raise ValueError(
                f"InfoBIM IFC node merge capability not found for state: "
                f"{to_state.value} (id: {capability_id})"
            )

        CapabilityExecutor.execute(capability_type(), self._context)
        self._performed.add(to_state)

    def validate_state_transition(
        self,
        from_state: IfcNodeMergeProcessStatePort,
        to_state: IfcNodeMergeProcessStatePort,
    ) -> bool:
        return from_state != to_state and to_state in self._performed

    def bind_active_state(self, state: IfcNodeMergeProcessStatePort) -> None:
        self._active_state = state

    def execute(self) -> CommandResponse:
        worker: StateWorkerAdapter = StateWorkerAdapter(
            state_adapter=IfcNodeMergeProcessState,
            state_context_name=self.STATE_CONTEXT_NAME,
            handler=self,
            logger=self._logger,
            statechart_file_path=StatechartLocator.locate(
                self.STATECHART_PACKAGE,
                self.STATECHART_FILE,
            ),
        )
        worker.work()

        merged_file: str = str(RequiredParameter.of(self._context, "merged_ifc_path"))
        scope: IfcNodeMergeScope = IfcNodeMergeScope.of(self._context)
        elements: Any = self._context.get_parameter_value("federated_node_elements")
        if not isinstance(elements, list):
            raise ValueError("The state that finds the node did not say which elements are under it.")
        cached: Any = self._context.get_parameter_value("ifc_merge_cached")
        validated: Any = self._context.get_parameter_value("ifc_merged_validated")
        if validated is not True:
            raise ValueError("The state that validates the joined IFC file did not say it is valid.")
        project_path: Path = Path(RequiredParameter.of(self._context, "container_path")).expanduser().resolve()
        try:
            relative: str = Path(merged_file).relative_to(project_path).as_posix()
        except ValueError:
            relative = merged_file

        return CommandResponse(
            title="Federated Elements Joined",
            description=(
                f"The join of the {len(elements)} {scope.describe()} was already in {relative}."
                if cached is True
                else f"Joined the {len(elements)} {scope.describe()} in {relative}."
            ),
            content={
                "node": scope.node,
                "ifc_class": scope.ifc_class,
                "direct": scope.direct,
                "file": relative,
                "elements": elements,
                "cached": cached is True,
            },
        )
