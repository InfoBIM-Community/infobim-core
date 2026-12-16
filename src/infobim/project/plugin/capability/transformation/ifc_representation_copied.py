from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.element_reference import IfcElementReferenceCopy
from infobim.ifc.adapter.readonly_model import IfcReadonlyModel
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class IfcRepresentationCopiedCapability(TransactionCapability):
    """
    Copies the representation of the element to the new IFC file, and links it to the element there.

    The representation is the IfcProductDefinitionShape the element references in the model it comes from, copied with
    everything it reaches: its shape representations, the geometric items of each and the representation contexts they
    are measured in. An element that has no representation has nothing to copy, and its copy has none: the state is
    reached all the same, and says that no representation was copied.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_representation_copied"
        ),
        version="1.0.0",
        name="IFC Representation Copied",
        description="Copy the representation of the element to the new IFC file and link it to the element.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "representation", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The representation was copied and linked to the element."},
            "debug_entry": {"en": "Copying the representation of the element."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_REPRESENTATION_COPIED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_REPRESENTATION_COPIED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        import ifcopenshell

        source_path: Path = Path(str(RequiredParameter.of(context, "ifc_element_model_path")))
        guid: str = str(RequiredParameter.of(context, "ifc_element_guid"))
        federated_path: Path = Path(str(RequiredParameter.of(context, "federated_ifc_path")))

        source: Any = IfcReadonlyModel.open(source_path)
        element: Any = source.by_guid(guid)
        federated: Any = ifcopenshell.open(str(federated_path))
        copied: Any = IfcElementReferenceCopy.copy(element, federated, federated.by_guid(guid), "Representation")
        if copied is not None:
            federated.write(str(federated_path))

        context.set_parameter_value("ifc_representation_copied", copied is not None)

        return {
            "resulting_state": IfcElementFederateProcessState.IFC_REPRESENTATION_COPIED,
            "federated_ifc_path": str(federated_path),
            "ifc_representation_copied": copied is not None,
        }
