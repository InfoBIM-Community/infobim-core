from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.project.domain.model.contract import ProjectContract
from infobim.project.plugin.machine.ifc_node_merge.scope import IfcNodeMergeScope
from infobim.project.plugin.machine.ifc_node_merge.state import IfcNodeMergeProcessState


class FederatedNodeFoundCapability(TransactionCapability):
    """
    Finds, in the index of the federation, the federated elements of the scope of the join (see ``IfcNodeMergeScope``).

    The node ``--guid`` names is a site, a building, a storey or a space, by its GlobalId, and what is under it is every element the
    index says is in it: a building has the elements of its storeys and spaces, too. ``--direct`` leaves out those of the places under
    the node, and with no node it is the elements that are in no place; ``--ifc-class`` leaves out those of other classes. A scope with
    no element in the index and an element whose file is not there are errors that say so.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "federated_node_found"
        ),
        version="1.0.0",
        name="Federated Node Found",
        description="The federated elements of what is to be joined were found.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "federate", "merge"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The federated elements of what is to be joined were found."},
            "debug_entry": {"en": "Working."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcNodeMergeProcessState.FEDERATED_NODE_FOUND.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcNodeMergeProcessState.FEDERATED_NODE_FOUND.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        scope: IfcNodeMergeScope = IfcNodeMergeScope.of(context)

        under: List[Dict[str, Any]] = [entry for entry in IfcElementIndex.read(project_path) if scope.holds(entry)]
        if not under:
            raise LookupError(f"The federation has no {scope.describe()}.")
        missing: List[str] = [entry["file"] for entry in under if not project_path.joinpath(entry["file"]).is_file()]
        if missing:
            raise FileNotFoundError(f"The files of the {scope.describe()} are not there: {', '.join(sorted(missing))}.")

        elements: List[str] = sorted(entry["guid"] for entry in under)
        files: Dict[str, str] = {entry["guid"]: entry["file"] for entry in under}
        context.set_parameter_value("federated_node_elements", elements)
        context.set_parameter_value("federated_node_files", files)

        return {"resulting_state": IfcNodeMergeProcessState.FEDERATED_NODE_FOUND, "federated_node_elements": elements}
