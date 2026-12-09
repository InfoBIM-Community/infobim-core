from infobim.project.adapter.relationship_capability import RelationshipCapability
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState
from ontobdc.shared.domain.model.capability import CapabilityMetadata


class IfcStructuralMembersReferencedCapability(RelationshipCapability):
    """
    Keeps the IfcRelAssignsToProduct relationships that assign the element to structural members in its copy. See ``RelationshipCapability`` and ``RELATIONSHIP_STATES``.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_structural_members_referenced"
        ),
        version="1.0.0",
        name="IFC Structural Members Referenced",
        description="Keep the IfcRelAssignsToProduct relationships that assign the element to structural members in its copy.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "ifcrelconnectsstructuralelement", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IfcRelAssignsToProduct relationships that assign the element to structural members were kept."},
            "debug_entry": {"en": "Keeping the IfcRelAssignsToProduct relationships that assign the element to structural members."},
        },
    )

    KEY = "structural_members"
    STATE = IfcElementFederateProcessState.IFC_STRUCTURAL_MEMBERS_REFERENCED
