from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.container.adapter.file_move import FileMoveRequest
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.project.adapter.path_references import PathReferences
from infobim.project.plugin.machine.project_file_move.state import ProjectFileMoveProcessState


class IfcOriginalsRepointedCapability(TransactionCapability):
    """
    Puts the new path of the IFC file in the reference to the original every federated element has.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_originals_repointed"
        ),
        version="1.0.0",
        name="IFC Originals Repointed",
        description="Make the elements of the federation that were copied from a moved IFC file refer to where the file is now.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "move"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "IFC Originals Repointed."},
            "debug_entry": {"en": "Reaching the state IFC Originals Repointed."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return ProjectFileMoveProcessState.IFC_ORIGINALS_REPOINTED.label(lang)

    def description(self, lang: str = "en") -> str:
        return ProjectFileMoveProcessState.IFC_ORIGINALS_REPOINTED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        source, destination = FileMoveRequest.paths(context)
        old: str = FileMoveRequest.relative(context, source)
        new: str = FileMoveRequest.relative(context, destination)
        project: Path = FileMoveRequest.container(context)

        changed: Dict[str, int] = PathReferences.ifc_originals(project, old, new)

        return {"resulting_state": ProjectFileMoveProcessState.IFC_ORIGINALS_REPOINTED, "references": changed}
