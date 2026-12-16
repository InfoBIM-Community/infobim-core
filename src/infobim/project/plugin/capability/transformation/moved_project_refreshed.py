from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.cli.domain.response.command import CommandResponse, ExceptionCommandResponse
from ontobdc.container.plugin.machine.container_refresh.machine import ContainerRefreshStateTransitionHandler
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.project.plugin.machine.project_file_move.state import ProjectFileMoveProcessState
from infobim.project.plugin.machine.project_refresh.machine import ProjectRefreshStateTransitionHandler


class MovedProjectRefreshedCapability(TransactionCapability):
    """
    Refreshes the project the way ``project --refresh`` does: the container refresh, and the InfoBIM refresh on top of it.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "moved_project_refreshed"
        ),
        version="1.0.0",
        name="Moved Project Refreshed",
        description="Refresh the project from the files it holds now, by the container refresh and then by the project refresh.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "move", "refresh"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "Moved Project Refreshed."},
            "debug_entry": {"en": "Reaching the state Moved Project Refreshed."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return ProjectFileMoveProcessState.MOVED_PROJECT_REFRESHED.label(lang)

    def description(self, lang: str = "en") -> str:
        return ProjectFileMoveProcessState.MOVED_PROJECT_REFRESHED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        container: CommandResponse = ContainerRefreshStateTransitionHandler(context=context).execute()
        if isinstance(container, ExceptionCommandResponse):
            raise RuntimeError(f"The container refresh after the move failed: {container.description}")
        project: CommandResponse = ProjectRefreshStateTransitionHandler(context=context).execute()
        if isinstance(project, ExceptionCommandResponse):
            raise RuntimeError(f"The project refresh after the move failed: {project.description}")

        return {
            "resulting_state": ProjectFileMoveProcessState.MOVED_PROJECT_REFRESHED,
            "container_visited_states": (container.content or {}).get("visited_states", []),
            "project_visited_states": (project.content or {}).get("visited_states", []),
        }
