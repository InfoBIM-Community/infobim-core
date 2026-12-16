from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.original_reference import IfcOriginalFile
from infobim.ifc.adapter.readonly_model import IfcReadonlyModel
from infobim.ifc.adapter.storey_normalization import IfcStoreyNormalization
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class IfcStoreysNormalizedCapability(TransactionCapability):
    """
    Makes the storeys the new IFC file points to the storeys of the federation. See ``IfcStoreyNormalization``.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_storeys_normalized"
        ),
        version="1.0.0",
        name="IFC Storeys Normalized",
        description="Point the storeys of the new IFC file to the storeys of the federation: the one it has, a coincident one, or the one imported from the original.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "storey", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The storeys of the new IFC file were normalized."},
            "debug_entry": {"en": "Normalizing the storeys of the new IFC file."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_STOREYS_NORMALIZED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_STOREYS_NORMALIZED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        import ifcopenshell

        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        source_path: Path = Path(str(RequiredParameter.of(context, "ifc_element_model_path")))
        directory: Path = Path(str(RequiredParameter.of(context, "federated_directory_path")))
        federated_path: Path = Path(str(RequiredParameter.of(context, "federated_ifc_path")))
        origin: IfcOriginalFile = IfcOriginalFile(
            str(RequiredParameter.of(context, "ifc_original_location")), str(RequiredParameter.of(context, "ifc_original_sha256"))
        )

        source: Any = IfcReadonlyModel.open(source_path)
        federated: Any = ifcopenshell.open(str(federated_path))
        done: List[Dict[str, str]] = IfcStoreyNormalization.normalize(project_path, source, federated, directory, origin)
        if done:
            federated.write(str(federated_path))

        context.set_parameter_value("ifc_storeys_normalized", done)

        return {
            "resulting_state": IfcElementFederateProcessState.IFC_STOREYS_NORMALIZED,
            "federated_ifc_path": str(federated_path),
            "ifc_storeys_normalized": done,
        }
