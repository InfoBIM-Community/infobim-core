from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.ifc.adapter.element_location import IfcElementLocation
from infobim.ifc.adapter.element_phase import IfcElementPhase
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class IfcElementIndexedCapability(TransactionCapability):
    """
    Indexes the element in ``payload/triple/federated_elements.ttl``, with where it is in the spatial hierarchy. See ``IfcElementIndex``.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_element_indexed"
        ),
        version="1.0.0",
        name="IFC Element Indexed",
        description="Index the federated element, with its GlobalId, name, class, file and where it is in the spatial hierarchy.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "index", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The federated element was indexed."},
            "debug_entry": {"en": "Indexing the federated element."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_ELEMENT_INDEXED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_ELEMENT_INDEXED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        import ifcopenshell

        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        guid: str = str(RequiredParameter.of(context, "ifc_element_guid"))
        federated_path: Path = Path(str(RequiredParameter.of(context, "federated_ifc_path")))

        federated: Any = ifcopenshell.open(str(federated_path))
        element: Any = federated.by_guid(guid)
        entry: Dict[str, Any] = {
            "guid": guid,
            "name": element.Name,
            "ifc_class": str(element.is_a()),
            "file": federated_path.resolve().relative_to(project_path).as_posix(),
            "layout": None,
            "phase": IfcElementPhase.of(element, federated_path.parent),
            **IfcElementLocation.of(element),
        }
        IfcElementIndex.add(project_path, entry)

        context.set_parameter_value("ifc_element_indexed", entry)

        return {
            "resulting_state": IfcElementFederateProcessState.IFC_ELEMENT_INDEXED,
            "ifc_element_indexed": entry,
        }
