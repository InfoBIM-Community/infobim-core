from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.federated_merge import IfcFederatedMerge
from infobim.project.plugin.machine.ifc_node_merge.scope import IfcNodeMergeScope
from infobim.project.plugin.machine.ifc_node_merge.state import IfcNodeMergeProcessState


class IfcMergeSignedCapability(TransactionCapability):
    """
    Signs the join: the hashes of the files of the elements found, with the version of the joining, make the 16 digits that are in
    the name of the cached file, ``<scope key>.<signature>.ifc`` in the cache directory (the key is the one of the scope of the
    join, ``IfcNodeMergeScope.key``: the GlobalId of the node, then the class and ``direct`` when it has them).

    When that file is there it is the join of exactly these files, written whole and valid, so the join is not made again. The
    state says which file it is and whether it is already there.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_merge_signed"
        ),
        version="1.0.0",
        name="IFC Merge Signed",
        description="Sign the join with the hashes of the files of the elements, and look for it in the cache.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "federate", "merge", "cache"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The join was signed."},
            "debug_entry": {"en": "Signing the join."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcNodeMergeProcessState.IFC_MERGE_SIGNED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcNodeMergeProcessState.IFC_MERGE_SIGNED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        scope: IfcNodeMergeScope = IfcNodeMergeScope.of(context)
        directory: Path = Path(str(RequiredParameter.of(context, "cache_directory_path")))
        elements: Any = context.get_parameter_value("federated_node_elements")
        files: Any = context.get_parameter_value("federated_node_files")
        if not isinstance(elements, list) or not isinstance(files, dict):
            raise ValueError("The state that finds the node did not say which elements are under it.")

        signature: str = IfcFederatedMerge.signature(project_path, [(project_path / files[guid], guid) for guid in elements])
        target: Path = directory / f"{scope.key}.{signature}.ifc"
        cached: bool = target.is_file()

        context.set_parameter_value("ifc_merge_signature", signature)
        context.set_parameter_value("merged_ifc_path", str(target))
        context.set_parameter_value("ifc_merge_cached", cached)

        return {
            "resulting_state": IfcNodeMergeProcessState.IFC_MERGE_SIGNED,
            "ifc_merge_signature": signature,
            "merged_ifc_path": str(target),
            "ifc_merge_cached": cached,
        }
