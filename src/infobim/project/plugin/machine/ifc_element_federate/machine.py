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

from infobim.ifc.adapter.readonly_model import IfcReadonlyModel
from infobim.ifc.adapter.relationship_references import RELATIONSHIP_STATES
from infobim.project.plugin.machine.ifc_element_federate.port import (
    IfcElementFederateProcessStatePort,
    IfcElementFederateStateTransitionHandlerPort,
)
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class IfcElementFederateStateTransitionHandler(IfcElementFederateStateTransitionHandlerPort):
    """
    Drives the federation of an IFC element of a project.

    Nothing of the federation is kept between runs, so the machine always
    starts from the beginning and a state is reached only by having just
    performed it. Each state's capability is resolved by id through the
    CapabilityLoader, never imported concretely.
    """

    CAPABILITY_ID_PREFIX: ClassVar[str] = (
        "org.infobim.project.plugin.capability.transformation.target."
    )
    CAPABILITY_ROOT_PACKAGES: ClassVar[Tuple[str, ...]] = ("infobim",)
    STATECHART_PACKAGE: ClassVar[str] = "infobim.project.plugin.machine.ifc_element_federate"
    STATECHART_FILE: ClassVar[str] = "standard_ifc_element_federate.yaml"
    STATE_CONTEXT_NAME: ClassVar[str] = "IfcElementFederateProcessStatePort"

    def __init__(
        self,
        context: CliContextPort,
        logger: Optional[LogRepositoryPort] = None,
    ) -> None:
        self._context: CliContextPort = context
        self._logger: LogRepositoryPort = logger or NullLogRepository()
        self._active_state: IfcElementFederateProcessStatePort = IfcElementFederateProcessState.UNDEFINED
        self._performed: Set[IfcElementFederateProcessStatePort] = set()

    @property
    def current_state(self) -> IfcElementFederateProcessStatePort:
        return self._active_state

    def can_transit_to(self, to_state: IfcElementFederateProcessStatePort) -> bool:
        return to_state not in self._performed

    def perform_state_transition(self, to_state: IfcElementFederateProcessStatePort) -> None:
        self._logger.log_info(
            f"InfoBIM IFC element federate transition: "
            f"{self.current_state.value} -> {to_state.value}",
        )
        capability_id: str = f"{self.CAPABILITY_ID_PREFIX}{to_state.value.strip('_')}"
        capability_type: Optional[Type[CapabilityPort]] = CapabilityLoader(
            root_packages=self.CAPABILITY_ROOT_PACKAGES
        ).get(capability_id)
        if capability_type is None:
            raise ValueError(
                f"InfoBIM IFC element federate capability not found for state: "
                f"{to_state.value} (id: {capability_id})"
            )

        CapabilityExecutor.execute(capability_type(), self._context)
        self._performed.add(to_state)

    def validate_state_transition(
        self,
        from_state: IfcElementFederateProcessStatePort,
        to_state: IfcElementFederateProcessStatePort,
    ) -> bool:
        return from_state != to_state and to_state in self._performed

    def bind_active_state(self, state: IfcElementFederateProcessStatePort) -> None:
        self._active_state = state

    def execute(self) -> CommandResponse:
        with IfcReadonlyModel.reading():
            return self._execute()

    def _execute(self) -> CommandResponse:
        worker: StateWorkerAdapter = StateWorkerAdapter(
            state_adapter=IfcElementFederateProcessState,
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
        federated_directory: str = str(RequiredParameter.of(self._context, "federated_directory_path"))
        model_path: str = str(RequiredParameter.of(self._context, "ifc_element_model_path"))
        guid: str = str(RequiredParameter.of(self._context, "ifc_element_guid"))
        ifc_class: str = str(RequiredParameter.of(self._context, "ifc_element_class"))
        federated_file: str = str(RequiredParameter.of(self._context, "federated_ifc_path"))
        owner_history_copied: Any = self._context.get_parameter_value("ifc_owner_history_copied")
        object_placement_copied: Any = self._context.get_parameter_value("ifc_object_placement_copied")
        representation_copied: Any = self._context.get_parameter_value("ifc_representation_copied")
        contexts_registered: Any = self._context.get_parameter_value("ifc_representation_contexts_registered")
        property_set_files: Any = self._context.get_parameter_value("ifc_property_set_files")
        original_location: str = str(RequiredParameter.of(self._context, "ifc_original_location"))
        original_sha256: str = str(RequiredParameter.of(self._context, "ifc_original_sha256"))
        aggregates: Any = self._context.get_parameter_value("ifc_aggregates_referenced")
        relationships: Dict[str, Any] = {
            state.key: self._context.get_parameter_value(f"ifc_relationships_{state.key}") for state in RELATIONSHIP_STATES
        }
        left: List[str] = [key for key, kept in relationships.items() if not isinstance(kept, list)]
        if left:
            raise ValueError(f"The states that keep the relationships did not say what they kept: {left}.")
        if not isinstance(aggregates, list):
            raise ValueError("The state that keeps the IfcRelAggregates relationships did not say which it kept.")
        if not isinstance(owner_history_copied, bool):
            raise ValueError("The state that copies the owner history did not say whether it copied one.")
        if not isinstance(object_placement_copied, bool):
            raise ValueError("The state that copies the object placement did not say whether it copied one.")
        if not isinstance(representation_copied, bool):
            raise ValueError("The state that copies the representation did not say whether it copied one.")
        if not isinstance(contexts_registered, list):
            raise ValueError("The state that registers the representation contexts did not say which it registered.")
        if not isinstance(property_set_files, list):
            raise ValueError("The state that copies the property sets did not say which it copied.")
        storeys: Any = self._context.get_parameter_value("ifc_storeys_normalized")
        if not isinstance(storeys, list):
            raise ValueError("The state that normalizes the storeys did not say which it resolved.")
        indexed: Any = self._context.get_parameter_value("ifc_element_indexed")
        if not isinstance(indexed, dict):
            raise ValueError("The state that indexes the element did not say what it indexed.")
        validated: Any = self._context.get_parameter_value("ifc_validated")
        if validated is not True:
            raise ValueError("The state that validates the new IFC file did not say it is valid.")
        units_copied: Any = self._context.get_parameter_value("project_units_copied")
        if not isinstance(units_copied, list):
            raise ValueError("The units the project copied from the model were not told by the state that declares them.")

        parts: List[str] = ["its attributes"] + [
            f"its {name}"
            for name, copied in (
                ("owner history", owner_history_copied),
                ("object placement", object_placement_copied),
                ("representation", representation_copied),
            )
            if copied
        ]
        what: str = parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} and {parts[-1]}"
        sets: str = f", and its {len(property_set_files)} property set(s) to files of their own" if property_set_files else ""
        sets += f", with {len(aggregates)} element(s) it is aggregated with kept as references" if aggregates else ""
        kept: int = sum(len(items) for items in relationships.values())
        sets += f", and {kept} other relationship(s) kept" if kept else ""

        return CommandResponse(
            title="IFC Element Federation",
            description=f"The {ifc_class} {guid} of the model {Path(model_path).name} was copied, with {what}, to {Path(federated_file).name} in the federation directory of the project «{project_path.name}»{sets}.",
            content={
                "federated_directory": federated_directory,
                "ifc_element_model_path": model_path,
                "ifc_element_guid": guid,
                "ifc_element_class": ifc_class,
                "project_units_copied": units_copied,
                "federated_ifc_path": federated_file,
                "ifc_owner_history_copied": owner_history_copied,
                "ifc_object_placement_copied": object_placement_copied,
                "ifc_representation_copied": representation_copied,
                "ifc_representation_contexts_registered": contexts_registered,
                "ifc_property_set_files": property_set_files,
                "ifc_original_location": original_location,
                "ifc_original_sha256": original_sha256,
                "ifc_aggregates_referenced": aggregates,
                "ifc_relationships": relationships,
                "ifc_storeys_normalized": storeys,
                "ifc_element_indexed": indexed,
                "ifc_validated": validated,
                "ifc_attributes_copied": self._context.get_parameter_value("ifc_attributes_copied"),
                "ifc_attributes_left_out": self._context.get_parameter_value("ifc_attributes_left_out"),
            },
        )
