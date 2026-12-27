from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.domain.model.capability import CapabilityMetadata
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.project.plugin.machine.federation_place_create.state import FederationPlaceCreateProcessState
from infobim.ifc.adapter.federation_place import FederationPlace
from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.ifc.adapter.storey_index import IfcStoreyIndex


class PlaceIndexedCapability(TransactionCapability):
    """
    Puts the new place in the index of the federation and, a storey, in the index of the storeys.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id="org.infobim.project.plugin.capability.transformation.target.place_indexed",
        version="1.0.0",
        name="Place Indexed",
        description="Puts the new place in the index of the federation and, a storey, in the index of the storeys.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "federation"],
        supported_languages=["en", "pt-br"],
        log_message={"info": {"en": "The place is indexed."}, "debug_entry": {"en": "Puts the new place in the index of the federation and, a storey, in the index of the storeys."}},
    )

    def label(self, lang: str = "en") -> str:
        return "Place Indexed"

    def description(self, lang: str = "en") -> str:
        return "Puts the new place in the index of the federation and, a storey, in the index of the storeys."

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        ifc_class: str = RequiredParameter.of(context, "ifc_class")
        guid: str = RequiredParameter.of(context, "place_guid")
        file: str = RequiredParameter.of(context, "place_file")
        name: str = RequiredParameter.of(context, "element_name")
        levels: Any = context.get_parameter_value("place_levels")
        if not isinstance(levels, dict):
            raise ValueError("The state that writes the file of the place did not say the places it is in.")
        entry: Dict[str, Any] = {
            "guid": guid,
            "name": name,
            "ifc_class": ifc_class,
            "file": file,
            "layout": None,
            "phase": None,
            **levels,
        }
        if ifc_class == FederationPlace.STOREY_CLASS:
            IfcStoreyIndex.add(project_path, guid, name, file, context.get_parameter_value("place_elevation"), None)
        IfcElementIndex.add(project_path, entry)

        return {"resulting_state": FederationPlaceCreateProcessState.PLACE_INDEXED, "element": entry}
