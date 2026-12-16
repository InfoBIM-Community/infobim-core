from pathlib import Path
from typing import Any, ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.project.adapter.contract import ProjectGuard
from infobim.project.adapter.spreadsheet_arguments import SpreadsheetArguments
from infobim.project.adapter.spreadsheet_dictionary import SpreadsheetDictionary


class ProjectRefreshSpreadsheetCommand(CliCommandPort):
    """
    Write the sheet ``InfoBIM`` of a federated workbook again: the values are the ones the federation has now, and the rest
    of the sheet is the dictionary, so what a person changed in it is put back. Nothing else of the workbook is changed.
    The project is the one ``--global-id`` selects, or the one the current directory is in.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_refresh_spreadsheet",
        logical_component="project",
        description="Write the sheet of a federated Excel workbook again, from the dictionary and the federation.",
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
                "accepts": ["--refresh-spreadsheet"],
                "description": "Write the sheet of a federated Excel workbook again, from the dictionary and the federation.",
                "usage": "infobim project --refresh-spreadsheet --spreadsheet-path <workbook.xlsx> [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    ACTION_FLAG: ClassVar[str] = "--refresh-spreadsheet"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the command at the CLI routing stage."""
        if not args or args[0] != ProjectRefreshSpreadsheetCommand.COMPONENT:
            return False

        return ProjectRefreshSpreadsheetCommand._matches(args[1:])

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
        Write the sheet.

        Raises:
            LookupError: the workbook is not federated.
        """
        context: Any = self._request.context
        project_path: Path = Path(RequiredParameter.of(context, self.PROJECT_PATH_KEY)).expanduser().resolve()
        file: str = SpreadsheetArguments.workbook(project_path, RequiredParameter.of(context, SpreadsheetArguments.PATH_KEY))
        rows: int = SpreadsheetDictionary.write(project_path, file)

        return CommandResponse(
            title="Spreadsheet Refreshed",
            description=f"The sheet of {file} was written again, with {rows} row(s).",
            content={"file": file, "rows": rows},
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are the command: --refresh-spreadsheet and --spreadsheet-path with a value, and optionally --global-id with a value."""
        return SpreadsheetArguments.matches(scoped_args, ProjectRefreshSpreadsheetCommand.ACTION_FLAG, required=(SpreadsheetArguments.PATH_FLAG,), optional=())
