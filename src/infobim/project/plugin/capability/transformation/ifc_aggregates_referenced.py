from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.aggregates_reference import IfcAggregatesReference
from infobim.ifc.adapter.original_reference import IfcOriginalFile
from infobim.ifc.adapter.readonly_model import IfcReadonlyModel
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class IfcAggregatesReferencedCapability(TransactionCapability):
    """
    Keeps in the copy of the element the IfcRelAggregates relationships it has in its model.

    The elements the original is the whole of, and the one it is a part of, are not in the new file: each is stood in for
    by a proxy that carries the reference to the original, and the relationship is made again between the copy and the
    stand-ins. See ``IfcAggregatesReference``. An element with no such relationship leaves the file as it is.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_aggregates_referenced"
        ),
        version="1.0.0",
        name="IFC Aggregates Referenced",
        description="Keep the IfcRelAggregates relationships of the element in its copy, with references to the original.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "rel-aggregates", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IfcRelAggregates relationships of the element were kept."},
            "debug_entry": {"en": "Keeping the IfcRelAggregates relationships of the element."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_AGGREGATES_REFERENCED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_AGGREGATES_REFERENCED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        import ifcopenshell

        source_path: Path = Path(str(RequiredParameter.of(context, "ifc_element_model_path")))
        guid: str = str(RequiredParameter.of(context, "ifc_element_guid"))
        federated_path: Path = Path(str(RequiredParameter.of(context, "federated_ifc_path")))
        origin: IfcOriginalFile = IfcOriginalFile(
            str(RequiredParameter.of(context, "ifc_original_location")), str(RequiredParameter.of(context, "ifc_original_sha256"))
        )

        source: Any = IfcReadonlyModel.open(source_path)
        element: Any = source.by_guid(guid)
        federated: Any = ifcopenshell.open(str(federated_path))
        kept: List[Dict[str, str]] = IfcAggregatesReference.copy(federated, federated.by_guid(guid), element, origin)
        if kept:
            federated.write(str(federated_path))

        context.set_parameter_value("ifc_aggregates_referenced", kept)

        return {
            "resulting_state": IfcElementFederateProcessState.IFC_AGGREGATES_REFERENCED,
            "ifc_aggregates_referenced": kept,
        }
