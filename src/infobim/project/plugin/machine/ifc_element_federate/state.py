from typing import Any, Dict

from infobim.project.plugin.machine.ifc_element_federate.port import IfcElementFederateProcessStatePort


class IfcElementFederateProcessState(IfcElementFederateProcessStatePort):
    """
    The states the federation of an IFC element of a project passes through.
    For now there are thirty: the directory the federation keeps what it
    produces in is put in place in the reserved InfoBIM dataset, then the
    element is found in the IFC model, then the project declares the units
    of the model, then the element is copied, with its attributes, to a new
    IFC file of that directory, then the IfcOwnerHistory of the element is
    copied to the file and linked to the element, then so are its
    IfcObjectPlacement and its representation, then the representation
    contexts the representation brought are registered in the IfcProject of
    the file, then each property set the element is defined by is copied to
    an IFC file of its own and the element points to it, then the element
    points to the original it was copied from, then its IfcRelAggregates
    relationships are kept, with references to the elements they relate it
    to, then each of the other relationships of the element (nests, containment, voids, fills, connections, ports,
    coverings, space boundaries and its associations) is kept in the copy, one in each state, then so are its
    declarations, its structural members and its flow controls, and that is where the machine stops until the next
    states are added.
    """

    UNDEFINED = "__undefined__"
    FEDERATED_DIRECTORY_READY = "__federated_directory_ready__"
    IFC_ELEMENT_FOUND = "__ifc_element_found__"
    UNITS_DECLARED = "__units_declared__"
    IFC_ELEMENT_COPIED = "__ifc_element_copied__"
    IFC_OWNER_HISTORY_COPIED = "__ifc_owner_history_copied__"
    IFC_OBJECT_PLACEMENT_COPIED = "__ifc_object_placement_copied__"
    IFC_REPRESENTATION_COPIED = "__ifc_representation_copied__"
    IFC_REPRESENTATION_CONTEXTS_REGISTERED = "__ifc_representation_contexts_registered__"
    IFC_PROPERTY_SETS_COPIED = "__ifc_property_sets_copied__"
    IFC_ORIGINAL_REFERENCED = "__ifc_original_referenced__"
    IFC_AGGREGATES_REFERENCED = "__ifc_aggregates_referenced__"
    IFC_NESTS_REFERENCED = "__ifc_nests_referenced__"
    IFC_CONTAINMENT_REFERENCED = "__ifc_containment_referenced__"
    IFC_SPATIAL_REFERENCES_REFERENCED = "__ifc_spatial_references_referenced__"
    IFC_VOIDS_REFERENCED = "__ifc_voids_referenced__"
    IFC_FILLS_REFERENCED = "__ifc_fills_referenced__"
    IFC_CONNECTIONS_REFERENCED = "__ifc_connections_referenced__"
    IFC_PORTS_REFERENCED = "__ifc_ports_referenced__"
    IFC_COVERINGS_REFERENCED = "__ifc_coverings_referenced__"
    IFC_SPACE_BOUNDARIES_REFERENCED = "__ifc_space_boundaries_referenced__"
    IFC_MATERIAL_ASSOCIATED = "__ifc_material_associated__"
    IFC_CLASSIFICATION_ASSOCIATED = "__ifc_classification_associated__"
    IFC_DOCUMENT_ASSOCIATED = "__ifc_document_associated__"
    IFC_LIBRARY_ASSOCIATED = "__ifc_library_associated__"
    IFC_CONSTRAINT_ASSOCIATED = "__ifc_constraint_associated__"
    IFC_APPROVAL_ASSOCIATED = "__ifc_approval_associated__"
    IFC_DECLARATIONS_REFERENCED = "__ifc_declarations_referenced__"
    IFC_STRUCTURAL_MEMBERS_REFERENCED = "__ifc_structural_members_referenced__"
    IFC_FLOW_CONTROLS_REFERENCED = "__ifc_flow_controls_referenced__"
    IFC_STOREYS_NORMALIZED = "__ifc_storeys_normalized__"
    IFC_ELEMENT_INDEXED = "__ifc_element_indexed__"
    # IFC_VALIDATED is, and always has to be, the last state of the machine: every state that is added goes before it.
    IFC_VALIDATED = "__ifc_validated__"

    def __init__(self, _: str) -> None:
        self._labels: Dict[str, str] = {}
        self._descriptions: Dict[str, str] = {}

    def bind_presentation_metadata(
        self,
        label: Any = None,
        description: Any = None,
    ) -> None:
        self._labels = self._normalize_presentation_metadata(label)
        self._descriptions = self._normalize_presentation_metadata(description)

    def label(self, lang: str = "en") -> str:
        return self._localized_presentation_metadata(
            values=self._labels,
            lang=lang,
            default=self.value,
        )

    def description(self, lang: str = "en") -> str:
        return self._localized_presentation_metadata(
            values=self._descriptions,
            lang=lang,
            default="",
        )

    @staticmethod
    def get_state(state: str) -> "IfcElementFederateProcessState":
        return getattr(IfcElementFederateProcessState, state.upper())

    @staticmethod
    def _normalize_presentation_metadata(value: Any) -> Dict[str, str]:
        if isinstance(value, str):
            return {"en": value}
        if not isinstance(value, dict):
            return {}

        return {
            str(language).strip().lower().replace("_", "-"): str(text)
            for language, text in value.items()
            if str(language).strip() and text is not None
        }

    @staticmethod
    def _localized_presentation_metadata(
        values: Dict[str, str],
        lang: str,
        default: str,
    ) -> str:
        normalized_lang: str = lang.strip().lower().replace("_", "-")
        return values.get(normalized_lang, values.get("en", default))
