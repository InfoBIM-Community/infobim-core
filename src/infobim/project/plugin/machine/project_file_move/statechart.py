from typing import ClassVar, Dict

from ontobdc.container.plugin.machine.file_move.statechart import FileMoveStatechart


class ProjectFileMoveStatechart(FileMoveStatechart):
    """
    The statechart of the move of a file or folder of a project: the container's states, whose capabilities are the
    container's, and the project's own.
    """

    PACKAGE: ClassVar[str] = "infobim.project.plugin.machine.project_file_move"
    FILE: ClassVar[str] = "standard_project_file_move.yaml"
    STATE_CONTEXT_NAME: ClassVar[str] = "ProjectFileMoveProcessStatePort"

    CAPABILITY_IDS: ClassVar[Dict[str, str]] = {
        **{
            name: capability_id
            for name, capability_id in FileMoveStatechart.CAPABILITY_IDS.items()
            if name != "moved_container_refreshed"
        },
        "ifc_originals_repointed": "org.infobim.project.plugin.capability.transformation.target.ifc_originals_repointed",
        "element_drawings_repointed": "org.infobim.project.plugin.capability.transformation.target.element_drawings_repointed",
        "spreadsheets_repointed": "org.infobim.project.plugin.capability.transformation.target.spreadsheets_repointed",
        "moved_project_refreshed": "org.infobim.project.plugin.capability.transformation.target.moved_project_refreshed",
    }
