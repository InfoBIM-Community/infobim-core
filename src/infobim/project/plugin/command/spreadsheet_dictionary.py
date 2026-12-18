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
from infobim.project.adapter.spreadsheet_workbook import SpreadsheetWorkbook


class ProjectSpreadsheetDictionaryCommand(CliCommandPort):
    """
    List the dictionary of a federated workbook: each entry with the place it has in the sheet ``InfoBIM`` (``row``), the
    element, its class, the property and the value the federation has now (the value is empty when the element left the
    federation); a sum has no element, and the name filter of the names of the elements it adds up (``name_pattern``). The project is the one ``--global-id`` selects, or the one the current directory is in.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_spreadsheet_dictionary",
        logical_component="project",
        description="List the dictionary of a federated Excel workbook.",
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
                "accepts": ["--spreadsheet-dictionary"],
                "description": "List the dictionary of a federated Excel workbook.",
                "usage": "infobim project --spreadsheet-dictionary --spreadsheet-path <workbook.xlsx> [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    ACTION_FLAG: ClassVar[str] = "--spreadsheet-dictionary"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the command at the CLI routing stage."""
        if not args or args[0] != ProjectSpreadsheetDictionaryCommand.COMPONENT:
            return False

        return ProjectSpreadsheetDictionaryCommand._matches(args[1:])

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
        The entries of the dictionary, with their values.

        Raises:
            LookupError: the workbook is not federated.
        """
        context: Any = self._request.context
        project_path: Path = Path(RequiredParameter.of(context, self.PROJECT_PATH_KEY)).expanduser().resolve()
        file: str = SpreadsheetArguments.workbook(project_path, RequiredParameter.of(context, SpreadsheetArguments.PATH_KEY))
        entries: List[Dict[str, Any]] = FederatedSpreadsheets.find(project_path, file)["entries"]
        described: List[Dict[str, Any]] = SpreadsheetDictionary.describe(project_path, file)
        rows: List[List[Any]] = [each["row"] for each in described]

        return CommandResponse(
            title="Spreadsheet Dictionary",
            description=f"The dictionary of {file} has {len(rows)} entr{'y' if len(rows) == 1 else 'ies'}.",
            content={
                "file": file,
                "sheet": SpreadsheetWorkbook.SHEET_NAME,
                "entries": [
                    {
                        "row": entry["index"] + SpreadsheetWorkbook.FIRST_ROW - 1,
                        "guid": entry["guid"],
                        "uri": row[0],
                        "ifc_class": entry["ifc_class"],
                        "property_set": entry["property_set"],
                        "property": entry["property"],
                        "name_pattern": entry["name_pattern"],
                        "value": row[3],
                        "unit": each["unit"],
                        "terms": each["terms"],
                        "error": each["error"],
                    }
                    for entry, row, each in zip(entries, rows, described)
                ],
            },
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are the command: --spreadsheet-dictionary and --spreadsheet-path with a value, and optionally --global-id with a value."""
        return SpreadsheetArguments.matches(scoped_args, ProjectSpreadsheetDictionaryCommand.ACTION_FLAG, required=(SpreadsheetArguments.PATH_FLAG,), optional=())
