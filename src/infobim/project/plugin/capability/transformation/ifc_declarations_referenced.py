from infobim.project.adapter.relationship_capability import RelationshipCapability
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState
from ontobdc.shared.domain.model.capability import CapabilityMetadata


class IfcDeclarationsReferencedCapability(RelationshipCapability):
    """
    Keeps the IfcRelDeclares relationships of the element in its copy. See ``RelationshipCapability`` and ``RELATIONSHIP_STATES``.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_declarations_referenced"
        ),
        version="1.0.0",
        name="IFC Declarations Referenced",
        description="Keep the IfcRelDeclares relationships of the element in its copy.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "ifcreldeclares", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IfcRelDeclares relationships of the element were kept."},
            "debug_entry": {"en": "Keeping the IfcRelDeclares relationships of the element."},
        },
    )

    KEY = "declarations"
    STATE = IfcElementFederateProcessState.IFC_DECLARATIONS_REFERENCED
