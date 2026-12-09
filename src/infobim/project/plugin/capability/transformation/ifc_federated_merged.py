from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.federated_merge import IfcFederatedMerge
from infobim.project.plugin.machine.ifc_node_merge.state import IfcNodeMergeProcessState


class IfcFederatedMergedCapability(TransactionCapability):
    """
    Joins the files of the federated elements under the node in a new IFC file, which is written beside the cached file under
    another name (``.tmp``): it only takes the name of the cache when it is valid, and a join that was cut short is never taken as
    one. When the cache already has the join of these files, nothing is done.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_federated_merged"
        ),
        version="1.0.0",
        name="IFC Federated Merged",
        description="The files of the elements were joined in one IFC file.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "federate", "merge"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The files of the elements were joined in one IFC file."},
            "debug_entry": {"en": "Working."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcNodeMergeProcessState.IFC_FEDERATED_MERGED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcNodeMergeProcessState.IFC_FEDERATED_MERGED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        target: Path = Path(str(RequiredParameter.of(context, "merged_ifc_path")))
        cached: Any = context.get_parameter_value("ifc_merge_cached")
        if not isinstance(cached, bool):
            raise ValueError("The state that signs the join did not say whether the cache has it.")

        written: str = ""
        if not cached:
            elements: Any = context.get_parameter_value("federated_node_elements")
            files: Any = context.get_parameter_value("federated_node_files")
            if not isinstance(elements, list) or not isinstance(files, dict):
                raise ValueError("The state that finds the node did not say which elements are under it.")
            pending: Path = target.with_name(target.name + ".tmp")
            IfcFederatedMerge.merge(project_path, [(project_path / files[guid], guid) for guid in elements], pending)
            written = str(pending)
        context.set_parameter_value("ifc_merge_pending_path", written)

        return {"resulting_state": IfcNodeMergeProcessState.IFC_FEDERATED_MERGED, "ifc_merge_pending_path": written}
