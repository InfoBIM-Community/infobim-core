from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.element_reference import IfcElementReferenceCopy
from infobim.ifc.adapter.readonly_model import IfcReadonlyModel
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class IfcObjectPlacementCopiedCapability(TransactionCapability):
    """
    Copies the IfcObjectPlacement of the element to the new IFC file, and links it to the element there.

    The placement is the one the element references in the model it comes from, copied with everything it reaches: the
    placement it is relative to, and the one of that, up the chain, each with its axes and points, so that the element
    keeps the position it has. The spatial elements those placements belong to (the site, the building, the storey) are
    not copied. An element that has no placement has nothing to copy, and its copy has none: the state is reached all
    the same, and says that no placement was copied. The exception is an element with a shape (an IfcShapeRepresentation
    in its representation) and no placement, which the schema does not allow (IfcProduct.WR1): that fails here.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_object_placement_copied"
        ),
        version="1.0.0",
        name="IFC Object Placement Copied",
        description="Copy the IfcObjectPlacement of the element to the new IFC file and link it to the element.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "object-placement", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IfcObjectPlacement was copied and linked to the element."},
            "debug_entry": {"en": "Copying the IfcObjectPlacement of the element."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_OBJECT_PLACEMENT_COPIED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_OBJECT_PLACEMENT_COPIED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        import ifcopenshell

        source_path: Path = Path(str(RequiredParameter.of(context, "ifc_element_model_path")))
        guid: str = str(RequiredParameter.of(context, "ifc_element_guid"))
        federated_path: Path = Path(str(RequiredParameter.of(context, "federated_ifc_path")))

        source: Any = IfcReadonlyModel.open(source_path)
        element: Any = source.by_guid(guid)
        if element.ObjectPlacement is None and element.Representation is not None and any(
            representation.is_a("IfcShapeRepresentation") for representation in element.Representation.Representations
        ):
            raise ValueError(
                f"The {element.is_a()} {guid} has a shape and no ObjectPlacement, and a product with a shape has to have one (IfcProduct.WR1)."
            )
        federated: Any = ifcopenshell.open(str(federated_path))
        copied: Any = IfcElementReferenceCopy.copy(element, federated, federated.by_guid(guid), "ObjectPlacement")
        if copied is not None:
            federated.write(str(federated_path))

        context.set_parameter_value("ifc_object_placement_copied", copied is not None)

        return {
            "resulting_state": IfcElementFederateProcessState.IFC_OBJECT_PLACEMENT_COPIED,
            "federated_ifc_path": str(federated_path),
            "ifc_object_placement_copied": copied is not None,
        }
