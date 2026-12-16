from pathlib import Path
from typing import Any, ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.project.adapter.contract import ProjectGuard
from infobim.project.adapter.spreadsheet_arguments import SpreadsheetArguments
from infobim.project.adapter.federated_spreadsheets import FederatedSpreadsheets


class ProjectFederatedSpreadsheetsCommand(CliCommandPort):
    """
    List the Excel workbooks that are federated in an InfoBIM project: each with its path and the number of entries of its
    dictionary. The project is the one ``--global-id`` selects, or the one the current directory is in.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_federated_spreadsheets",
        logical_component="project",
        description="List the federated Excel workbooks of an InfoBIM Project.",
        arguments=[
            {
                "accepts": ["--global-id"],
                "valued": True,
                "parameter": "global_id",
                "description": (
                    "Select the project by the GlobalId carried by its "
                    "IfcProject or by the container storage identifier. "
                    "When omitted, resolve the project from the current "
                    "working directory."
                ),
                "type": "str",
            },
            {
                "accepts": ["--federated-spreadsheets"],
                "description": "List the federated Excel workbooks of an InfoBIM Project.",
                "usage": "infobim project --federated-spreadsheets [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    ACTION_FLAG: ClassVar[str] = "--federated-spreadsheets"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the command at the CLI routing stage."""
        if not args or args[0] != ProjectFederatedSpreadsheetsCommand.COMPONENT:
            return False

        return ProjectFederatedSpreadsheetsCommand._matches(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        """Check that the arguments are the command and that the project they select is an InfoBIM project."""
        if not self._matches(self._request.command_args):
            return False

        project_path: Any = self._request.context.get_parameter_value(self.PROJECT_PATH_KEY)
        if not isinstance(project_path, str) or not project_path.strip():
            return False

        ProjectGuard.guard(Path(project_path).expanduser().resolve(), self._request.context.root_path)

        return True

    def run(self) -> CommandResponse:
        """
        The federated workbooks.
        """
        context: Any = self._request.context
        project_path: Path = Path(RequiredParameter.of(context, self.PROJECT_PATH_KEY)).expanduser().resolve()
        spreadsheets: List[Dict[str, Any]] = [
            {"file": item["file"], "entries": len(item["entries"])} for item in FederatedSpreadsheets.read(project_path)
        ]

        return CommandResponse(
            title="Federated Spreadsheets",
            description=f"The project «{project_path.name}» has {len(spreadsheets)} federated workbook(s).",
            content={"spreadsheets": spreadsheets},
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are the command: --federated-spreadsheets, and optionally --global-id with a value."""
        return SpreadsheetArguments.matches(scoped_args, ProjectFederatedSpreadsheetsCommand.ACTION_FLAG, required=(), optional=())
