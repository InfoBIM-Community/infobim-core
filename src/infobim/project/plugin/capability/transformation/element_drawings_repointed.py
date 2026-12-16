from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.container.adapter.file_move import FileMoveRequest
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.project.adapter.path_references import PathReferences
from infobim.project.plugin.machine.project_file_move.state import ProjectFileMoveProcessState


class ElementDrawingsRepointedCapability(TransactionCapability):
    """
    Puts the new path of the drawing in the index of the federated elements, on the layouts of it.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "element_drawings_repointed"
        ),
        version="1.0.0",
        name="Element Drawings Repointed",
        description="Make the index of the federated elements say the moved drawings where they are now.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "move"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "Element Drawings Repointed."},
            "debug_entry": {"en": "Reaching the state Element Drawings Repointed."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return ProjectFileMoveProcessState.ELEMENT_DRAWINGS_REPOINTED.label(lang)

    def description(self, lang: str = "en") -> str:
        return ProjectFileMoveProcessState.ELEMENT_DRAWINGS_REPOINTED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        source, destination = FileMoveRequest.paths(context)
        old: str = FileMoveRequest.relative(context, source)
        new: str = FileMoveRequest.relative(context, destination)
        project: Path = FileMoveRequest.container(context)

        changed: int = PathReferences.element_drawings(project, old, new)

        return {"resulting_state": ProjectFileMoveProcessState.ELEMENT_DRAWINGS_REPOINTED, "references": changed}
