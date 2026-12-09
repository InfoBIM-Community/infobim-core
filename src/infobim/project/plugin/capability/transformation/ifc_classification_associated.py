from infobim.project.adapter.relationship_capability import RelationshipCapability
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState
from ontobdc.shared.domain.model.capability import CapabilityMetadata


class IfcClassificationAssociatedCapability(RelationshipCapability):
    """
    Keeps the IfcRelAssociatesClassification relationships of the element in its copy. See ``RelationshipCapability`` and ``RELATIONSHIP_STATES``.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_classification_associated"
        ),
        version="1.0.0",
        name="IFC Classification Associated",
        description="Keep the IfcRelAssociatesClassification relationships of the element in its copy.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "ifcrelassociatesclassification", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IfcRelAssociatesClassification relationships of the element were kept."},
            "debug_entry": {"en": "Keeping the IfcRelAssociatesClassification relationships of the element."},
        },
    )

    KEY = "classification"
    STATE = IfcElementFederateProcessState.IFC_CLASSIFICATION_ASSOCIATED
