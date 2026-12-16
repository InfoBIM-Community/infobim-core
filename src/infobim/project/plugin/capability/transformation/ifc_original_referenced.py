from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.original_reference import IfcOriginalFile, IfcOriginalReference
from infobim.ifc.adapter.readonly_model import IfcReadonlyModel
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class IfcOriginalReferencedCapability(TransactionCapability):
    """
    Makes the copy of the element point to the element it was copied from.

    The pointer is an IfcDocumentReference associated to the copy: it says the IFC file the element is in, its
    GlobalId, its name, its description and its class. See ``IfcOriginalReference``.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_original_referenced"
        ),
        version="1.0.0",
        name="IFC Original Referenced",
        description="Associate to the copy of the element a reference to the original element: its file, GlobalId, name, description and class.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "external-reference", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The copy points to the original element."},
            "debug_entry": {"en": "Referencing the original element."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_ORIGINAL_REFERENCED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_ORIGINAL_REFERENCED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        import ifcopenshell

        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        source_path: Path = Path(str(RequiredParameter.of(context, "ifc_element_model_path")))
        guid: str = str(RequiredParameter.of(context, "ifc_element_guid"))
        federated_path: Path = Path(str(RequiredParameter.of(context, "federated_ifc_path")))

        source: Any = IfcReadonlyModel.open(source_path)
        original: Any = source.by_guid(guid)
        federated: Any = ifcopenshell.open(str(federated_path))
        origin: IfcOriginalFile = IfcOriginalFile.of(project_path, source_path)
        IfcOriginalReference.create(federated, federated.by_guid(guid), original, origin)
        federated.write(str(federated_path))

        context.set_parameter_value("ifc_original_location", origin.location)
        context.set_parameter_value("ifc_original_sha256", origin.sha256)

        return {
            "resulting_state": IfcElementFederateProcessState.IFC_ORIGINAL_REFERENCED,
            "ifc_original_location": origin.location,
            "ifc_original_sha256": origin.sha256,
        }
