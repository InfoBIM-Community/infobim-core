from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.file_validation import IfcFileValidation
from infobim.project.plugin.machine.ifc_node_merge.scope import IfcNodeMergeScope
from infobim.project.plugin.machine.ifc_node_merge.state import IfcNodeMergeProcessState


class IfcMergedValidatedCapability(TransactionCapability):
    """
    Validates the joined IFC file against the schema it declares, with the EXPRESS rules of it, and gives it its name in the cache.
    Any issue stops the machine with all of them told, and the file is removed: a file that is not valid is never taken as the join
    of the elements. The files of the scope that the cache has under other signatures are the joins of files that are not the ones
    of now, and are removed; the files of other scopes, even of the same node, are not of this join and are left. A join that was in
    the cache is already valid, and is left as it is.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_merged_validated"
        ),
        version="1.0.0",
        name="IFC Merged Validated",
        description="The joined IFC file is valid.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "federate", "merge"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The joined IFC file is valid."},
            "debug_entry": {"en": "Working."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcNodeMergeProcessState.IFC_MERGED_VALIDATED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcNodeMergeProcessState.IFC_MERGED_VALIDATED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        target: Path = Path(str(RequiredParameter.of(context, "merged_ifc_path")))
        scope: IfcNodeMergeScope = IfcNodeMergeScope.of(context)
        pending_value: Any = context.get_parameter_value("ifc_merge_pending_path")
        if not isinstance(pending_value, str):
            raise ValueError("The state that joins the elements did not say which file it wrote.")

        if pending_value:
            pending: Path = Path(pending_value)
            try:
                IfcFileValidation.check(pending)
            except ValueError:
                pending.unlink()
                raise
            pending.replace(target)
        elif not target.is_file():
            raise FileNotFoundError(f"The join {target} is not in the cache, and no file was written for it.")

        for stale in target.parent.glob(f"{scope.key}.*.ifc*"):
            if stale != target:
                stale.unlink()

        context.set_parameter_value("ifc_merged_validated", True)

        return {"resulting_state": IfcNodeMergeProcessState.IFC_MERGED_VALIDATED, "merged_ifc_path": str(target), "ifc_merged_validated": True}
