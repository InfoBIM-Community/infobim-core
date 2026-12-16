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
from infobim.project.adapter.spreadsheet_dictionary import SpreadsheetDictionary


class ProjectFederateSpreadsheetCommand(CliCommandPort):
    """
    Federate an Excel workbook (.xlsx) of an InfoBIM project.

    The workbook is a file of the person, in the project. Federating it makes it one of the federated workbooks, and gives
    it the sheet ``InfoBIM``, with the table ``InfoBIM``, where the dictionary of the workbook is written: what the person
    adds to the dictionary (``infobim project --spreadsheet-entry``) is a row there, with the URI of the element, its class,
    the property and the value, and the cells of the workbook point to those cells. Nothing else of the workbook is
    changed. The project is the one ``--global-id`` selects, or the one the current directory is in.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_federate_spreadsheet",
        logical_component="project",
        description="Federate an Excel workbook of an InfoBIM Project.",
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
                "accepts": ["--federate-spreadsheet"],
                "description": "Federate an Excel workbook of an InfoBIM Project.",
                "usage": "infobim project --federate-spreadsheet --spreadsheet-path <workbook.xlsx> [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    ACTION_FLAG: ClassVar[str] = "--federate-spreadsheet"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the command at the CLI routing stage."""
        if not args or args[0] != ProjectFederateSpreadsheetCommand.COMPONENT:
            return False

        return ProjectFederateSpreadsheetCommand._matches(args[1:])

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
        Federate the workbook and write its sheet.

        Raises:
            ValueError: the path is not of an .xlsx file of the person inside the project, or the workbook is federated already.
            FileNotFoundError: the workbook is not in the project.
        """
        context: Any = self._request.context
        project_path: Path = Path(RequiredParameter.of(context, self.PROJECT_PATH_KEY)).expanduser().resolve()
        file: str = SpreadsheetArguments.workbook(project_path, RequiredParameter.of(context, SpreadsheetArguments.PATH_KEY))
        FederatedSpreadsheets.federate(project_path, file)
        rows: int = SpreadsheetDictionary.write(project_path, file)

        return CommandResponse(
            title="Spreadsheet Federated",
            description=f"The workbook {file} is federated in «{project_path.name}».",
            content={"file": file, "rows": rows},
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are the command: --federate-spreadsheet and --spreadsheet-path with a value, and optionally --global-id with a value."""
        return SpreadsheetArguments.matches(scoped_args, ProjectFederateSpreadsheetCommand.ACTION_FLAG, required=(SpreadsheetArguments.PATH_FLAG,), optional=())
