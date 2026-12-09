from infobim.project.adapter.relationship_capability import RelationshipCapability
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState
from ontobdc.shared.domain.model.capability import CapabilityMetadata


class IfcMaterialAssociatedCapability(RelationshipCapability):
    """
    Keeps the IfcRelAssociatesMaterial relationships of the element in its copy. See ``RelationshipCapability`` and ``RELATIONSHIP_STATES``.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_material_associated"
        ),
        version="1.0.0",
        name="IFC Material Associated",
        description="Keep the IfcRelAssociatesMaterial relationships of the element in its copy.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "ifcrelassociatesmaterial", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IfcRelAssociatesMaterial relationships of the element were kept."},
            "debug_entry": {"en": "Keeping the IfcRelAssociatesMaterial relationships of the element."},
        },
    )

    KEY = "material"
    STATE = IfcElementFederateProcessState.IFC_MATERIAL_ASSOCIATED
