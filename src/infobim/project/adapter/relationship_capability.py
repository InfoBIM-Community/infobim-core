from pathlib import Path
from typing import Any, ClassVar, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.ifc.adapter.original_reference import IfcOriginalFile
from infobim.ifc.adapter.readonly_model import IfcReadonlyModel
from infobim.ifc.adapter.relationship_references import RELATIONSHIP_STATES, RelationshipState
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class RelationshipCapability(TransactionCapability):
    """
    The capability of a state that keeps one kind of relationship of the element in its copy.

    The kind is the one the registry ``RELATIONSHIP_STATES`` names by ``KEY``. The capability reads the original through
    ``IfcReadonlyModel`` and opens the new IFC file, keeps the relationships of the kind in the new file, and writes it
    only when there was one to keep. The new file is opened with ifcopenshell, because the state before this one may have
    written it. An element with none of the kind leaves the file as it is. What was kept is told in the context, as
    ``ifc_relationships_<KEY>``.
    """

    KEY: ClassVar[str]
    STATE: ClassVar[IfcElementFederateProcessState]

    def label(self, lang: str = "en") -> str:
        return self.STATE.label(lang)

    def description(self, lang: str = "en") -> str:
        return self.STATE.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        import ifcopenshell

        source_path: Path = Path(str(RequiredParameter.of(context, "ifc_element_model_path")))
        guid: str = str(RequiredParameter.of(context, "ifc_element_guid"))
        federated_path: Path = Path(str(RequiredParameter.of(context, "federated_ifc_path")))
        origin: IfcOriginalFile = IfcOriginalFile(
            str(RequiredParameter.of(context, "ifc_original_location")), str(RequiredParameter.of(context, "ifc_original_sha256"))
        )

        state: RelationshipState = next(item for item in RELATIONSHIP_STATES if item.key == self.KEY)
        source: Any = IfcReadonlyModel.open(source_path)
        element: Any = source.by_guid(guid)
        federated: Any = ifcopenshell.open(str(federated_path))
        kept: List[Dict[str, str]] = state.keep(federated, federated.by_guid(guid), element, origin)
        if kept:
            federated.write(str(federated_path))

        context.set_parameter_value(f"ifc_relationships_{self.KEY}", kept)

        return {"resulting_state": self.STATE, f"ifc_relationships_{self.KEY}": kept}
