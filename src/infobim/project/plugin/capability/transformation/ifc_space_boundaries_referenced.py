from infobim.project.adapter.relationship_capability import RelationshipCapability
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState
from ontobdc.shared.domain.model.capability import CapabilityMetadata


class IfcSpaceBoundariesReferencedCapability(RelationshipCapability):
    """
    Keeps the IfcRelSpaceBoundary relationships of the element in its copy. See ``RelationshipCapability`` and ``RELATIONSHIP_STATES``.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_space_boundaries_referenced"
        ),
        version="1.0.0",
        name="IFC Space Boundaries Referenced",
        description="Keep the IfcRelSpaceBoundary relationships of the element in its copy.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "ifcrelspaceboundary", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IfcRelSpaceBoundary relationships of the element were kept."},
            "debug_entry": {"en": "Keeping the IfcRelSpaceBoundary relationships of the element."},
        },
    )

    KEY = "space_boundaries"
    STATE = IfcElementFederateProcessState.IFC_SPACE_BOUNDARIES_REFERENCED
