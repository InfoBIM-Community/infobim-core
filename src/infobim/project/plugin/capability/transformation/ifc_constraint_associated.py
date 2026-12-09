from infobim.project.adapter.relationship_capability import RelationshipCapability
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState
from ontobdc.shared.domain.model.capability import CapabilityMetadata


class IfcConstraintAssociatedCapability(RelationshipCapability):
    """
    Keeps the IfcRelAssociatesConstraint relationships of the element in its copy. See ``RelationshipCapability`` and ``RELATIONSHIP_STATES``.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_constraint_associated"
        ),
        version="1.0.0",
        name="IFC Constraint Associated",
        description="Keep the IfcRelAssociatesConstraint relationships of the element in its copy.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "ifcrelassociatesconstraint", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IfcRelAssociatesConstraint relationships of the element were kept."},
            "debug_entry": {"en": "Keeping the IfcRelAssociatesConstraint relationships of the element."},
        },
    )

    KEY = "constraint"
    STATE = IfcElementFederateProcessState.IFC_CONSTRAINT_ASSOCIATED
