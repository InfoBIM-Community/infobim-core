from pathlib import Path
from typing import Any, ClassVar, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.project.adapter.contract import ProjectGuard
from infobim.project.adapter.spreadsheet_arguments import SpreadsheetArguments
from infobim.project.adapter.federated_spreadsheets import FederatedSpreadsheets
from infobim.project.adapter.spreadsheet_dictionary import SpreadsheetDictionary
from infobim.project.adapter.spreadsheet_workbook import SpreadsheetWorkbook


class ProjectSpreadsheetRemoveCommand(CliCommandPort):
    """
    Remove an entry from the dictionary of a federated workbook, by its row in the sheet ``InfoBIM``. The other entries keep
    their rows, so the cells of the workbook that point to them still do, and the row of the removed one is left empty, with
    the sheet written again. The project is the one ``--global-id`` selects, or the one the current directory is in.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_spreadsheet_remove",
        logical_component="project",
        description="Remove an entry from the dictionary of a federated Excel workbook.",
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
                "description": "The Excel workbook (.xlsx) of the project, by its path or relative to the project.",
                "type": "str",
            },
            {
                "accepts": ["--row"],
                "valued": True,
                "parameter": "spreadsheet_row",
                "description": "The row of the entry in the sheet InfoBIM, as the dictionary lists it.",
                "type": "str",
            },
            {
                "accepts": ["--spreadsheet-remove"],
                "description": "Remove an entry from the dictionary of a federated Excel workbook.",
                "usage": "infobim project --spreadsheet-remove --spreadsheet-path <workbook.xlsx> --row <row> [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    ACTION_FLAG: ClassVar[str] = "--spreadsheet-remove"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the command at the CLI routing stage."""
        if not args or args[0] != ProjectSpreadsheetRemoveCommand.COMPONENT:
            return False

        return ProjectSpreadsheetRemoveCommand._matches(args[1:])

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
        Remove the entry and write the sheet.

        Raises:
            LookupError: the workbook is not federated, or has no entry in the row.
            ValueError: the row is not a number of a row of the entries.
        """
        context: Any = self._request.context
        project_path: Path = Path(RequiredParameter.of(context, self.PROJECT_PATH_KEY)).expanduser().resolve()

        file: str = SpreadsheetArguments.workbook(project_path, RequiredParameter.of(context, SpreadsheetArguments.PATH_KEY))
        text: str = str(RequiredParameter.of(context, "spreadsheet_row"))
        if not text.isdigit() or int(text) < SpreadsheetWorkbook.FIRST_ROW:
            raise ValueError(f"The row {text} is not the row of an entry: they start at {SpreadsheetWorkbook.FIRST_ROW}.")
        row: int = int(text)
        FederatedSpreadsheets.remove_entry(project_path, file, row - SpreadsheetWorkbook.FIRST_ROW + 1)
        SpreadsheetDictionary.write(project_path, file)

        return CommandResponse(
            title="Spreadsheet Entry Removed",
            description=f"The entry of the row {row} was removed from the dictionary of {file}.",
            content={"file": file, "row": row},
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are the command: --spreadsheet-remove, --spreadsheet-path and --row with a value, and optionally --global-id with a value."""
        return SpreadsheetArguments.matches(
            scoped_args,
            ProjectSpreadsheetRemoveCommand.ACTION_FLAG,
            required=(SpreadsheetArguments.PATH_FLAG, "--row"),
            optional=(),
        )
