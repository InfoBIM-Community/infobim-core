from infobim.project.adapter.relationship_capability import RelationshipCapability
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState
from ontobdc.shared.domain.model.capability import CapabilityMetadata


class IfcSpatialReferencesReferencedCapability(RelationshipCapability):
    """
    Keeps the IfcRelReferencedInSpatialStructure relationships of the element in its copy. See ``RelationshipCapability`` and ``RELATIONSHIP_STATES``.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_spatial_references_referenced"
        ),
        version="1.0.0",
        name="IFC Spatial References Referenced",
        description="Keep the IfcRelReferencedInSpatialStructure relationships of the element in its copy.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "ifcrelreferencedinspatialstructure", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IfcRelReferencedInSpatialStructure relationships of the element were kept."},
            "debug_entry": {"en": "Keeping the IfcRelReferencedInSpatialStructure relationships of the element."},
        },
    )

    KEY = "spatial_references"
    STATE = IfcElementFederateProcessState.IFC_SPATIAL_REFERENCES_REFERENCED
