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


class ProjectUnfederateSpreadsheetCommand(CliCommandPort):
    """
    Take an Excel workbook (.xlsx) out of the federation of an InfoBIM project.

    The workbook stops being one of the federated workbooks, and its dictionary, the entries the person added to it, is forgotten. The
    workbook is not changed, nor deleted: it is a file of the person, and the sheet ``InfoBIM`` that federating it gave it stays as it was, for
    the person to keep or to delete. The workbook is named by its path as ``--federated-spreadsheets`` lists it, so one that is not in the
    project any more can be taken out too. The project is the one ``--global-id`` selects, or the one the current directory is in.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_unfederate_spreadsheet",
        logical_component="project",
        description="Take an Excel workbook out of the federation of an InfoBIM Project.",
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
                "accepts": ["--spreadsheet-path"],
                "valued": True,
                "parameter": "spreadsheet_path",
                "description": "The federated Excel workbook, by its path from the root of the project, as the federated workbooks list it.",
                "type": "str",
            },
            {
                "accepts": ["--unfederate-spreadsheet"],
                "description": "Take an Excel workbook out of the federation of an InfoBIM Project.",
                "usage": "infobim project --unfederate-spreadsheet --spreadsheet-path <workbook.xlsx> [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    ACTION_FLAG: ClassVar[str] = "--unfederate-spreadsheet"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the command at the CLI routing stage."""
        if not args or args[0] != ProjectUnfederateSpreadsheetCommand.COMPONENT:
            return False

        return ProjectUnfederateSpreadsheetCommand._matches(args[1:])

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
        Take the workbook out of the federation.

        Raises:
            LookupError: the workbook is not federated.
        """
        context: Any = self._request.context
        project_path: Path = Path(RequiredParameter.of(context, self.PROJECT_PATH_KEY)).expanduser().resolve()
        file: str = RequiredParameter.of(context, SpreadsheetArguments.PATH_KEY)
        entries: int = FederatedSpreadsheets.unfederate(project_path, file)

        return CommandResponse(
            title="Spreadsheet Unfederated",
            description=f"The workbook {file} is no longer federated in «{project_path.name}».",
            content={"file": file, "entries": entries},
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are the command: --unfederate-spreadsheet and --spreadsheet-path with a value, and optionally --global-id with a value."""
        return SpreadsheetArguments.matches(scoped_args, ProjectUnfederateSpreadsheetCommand.ACTION_FLAG, required=(SpreadsheetArguments.PATH_FLAG,), optional=())
