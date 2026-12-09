from infobim.project.adapter.relationship_capability import RelationshipCapability
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState
from ontobdc.shared.domain.model.capability import CapabilityMetadata


class IfcApprovalAssociatedCapability(RelationshipCapability):
    """
    Keeps the IfcRelAssociatesApproval relationships of the element in its copy. See ``RelationshipCapability`` and ``RELATIONSHIP_STATES``.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_approval_associated"
        ),
        version="1.0.0",
        name="IFC Approval Associated",
        description="Keep the IfcRelAssociatesApproval relationships of the element in its copy.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "ifcrelassociatesapproval", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IfcRelAssociatesApproval relationships of the element were kept."},
            "debug_entry": {"en": "Keeping the IfcRelAssociatesApproval relationships of the element."},
        },
    )

    KEY = "approval"
    STATE = IfcElementFederateProcessState.IFC_APPROVAL_ASSOCIATED
