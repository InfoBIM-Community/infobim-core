from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.project.domain.model.contract import ProjectContract
from infobim.project.plugin.machine.ifc_node_merge.state import IfcNodeMergeProcessState


class FederatedNodeFoundCapability(TransactionCapability):
    """
    Finds, in the index of the federation, the federated elements under the node ``--guid`` names.

    The node is a site, a building, a storey or a space, by its GlobalId, and what is under it is every element the index says is
    in it: a building has the elements of its storeys and spaces, too. A GlobalId that is none of the nodes of the index, a node
    with no element under it and an element whose file is not there are errors that say so.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "federated_node_found"
        ),
        version="1.0.0",
        name="Federated Node Found",
        description="The node and the federated elements under it were found.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "federate", "merge"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The node and the federated elements under it were found."},
            "debug_entry": {"en": "Working."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcNodeMergeProcessState.FEDERATED_NODE_FOUND.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcNodeMergeProcessState.FEDERATED_NODE_FOUND.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        node: str = str(RequiredParameter.of(context, "ifc_node_guid"))

        entries: List[Dict[str, Any]] = IfcElementIndex.read(project_path)
        under: List[Dict[str, Any]] = [
            entry
            for entry in entries
            if any(entry[level] is not None and entry[level]["guid"] == node for level in IfcElementIndex.LEVELS)
        ]
        if not under:
            raise LookupError(f"The federation has no element under {node}: it is no site, building, storey or space of an element of it.")
        missing: List[str] = [entry["file"] for entry in under if not project_path.joinpath(entry["file"]).is_file()]
        if missing:
            raise FileNotFoundError(f"The files of federated elements under {node} are not there: {', '.join(sorted(missing))}.")

        elements: List[str] = sorted(entry["guid"] for entry in under)
        files: Dict[str, str] = {entry["guid"]: entry["file"] for entry in under}
        context.set_parameter_value("federated_node_elements", elements)
        context.set_parameter_value("federated_node_files", files)

        return {"resulting_state": IfcNodeMergeProcessState.FEDERATED_NODE_FOUND, "federated_node_elements": elements}
