from pathlib import Path
from typing import Any, ClassVar, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.project.adapter.contract import ProjectGuard
from infobim.project.adapter.spreadsheet_arguments import SpreadsheetArguments
from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.project.adapter.federated_spreadsheets import FederatedSpreadsheets
from infobim.project.adapter.spreadsheet_dictionary import SpreadsheetDictionary
from infobim.project.adapter.spreadsheet_workbook import SpreadsheetWorkbook


class ProjectSpreadsheetSumCommand(CliCommandPort):
    """
    Add a sum to the dictionary of a federated workbook: the sum of a quantity (a property of a property set or quantity set, such
    as NetVolume) of the federated elements of an IFC class whose name matches a name filter (``*`` stands for any text, case does not matter: ``encam*``, ``*13``, ``*window*``). The sum takes the row after the
    last of the sheet ``InfoBIM`` and keeps it for ever; its value is what the federation says every time the sheet is written, so it
    follows the elements. Some element has to match, each one that does has to have the quantity as a number, and the dictionary
    cannot have the same sum twice. The project is the one ``--global-id`` selects, or the one the current directory is in.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_spreadsheet_sum",
        logical_component="project",
        description="Add the sum of a quantity of the federation to the dictionary of a federated Excel workbook.",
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
                "accepts": ["--ifc-class"],
                "valued": True,
                "parameter": "ifc_class",
                "description": "The IFC class of the elements that are added up, such as IfcWall.",
                "type": "str",
            },
            {
                "accepts": ["--name-pattern"],
                "valued": True,
                "parameter": "spreadsheet_name_pattern",
                "description": "The name filter: the whole name has to match it, whatever the case, with ``*`` for any text and ``?`` for one character (``encam*`` starts with encam, ``*13`` ends with 13, ``*window*`` has window in it): only the elements whose name matches are added up. ``*`` alone is every element of the class.",
                "type": "str",
            },
            {
                "accepts": ["--property"],
                "valued": True,
                "parameter": "spreadsheet_property",
                "description": "The quantity that is added up, by its name in the set.",
                "type": "str",
            },
            {
                "accepts": ["--property-set"],
                "valued": True,
                "parameter": "spreadsheet_property_set",
                "description": "The property set or quantity set of the quantity.",
                "type": "str",
            },
            {
                "accepts": ["--unit"],
                "valued": True,
                "parameter": "spreadsheet_unit",
                "description": "The unit the value is in (such as m³), for a value whose model gives it none. A model that has the unit keeps it, and the unit is not given.",
                "type": "str",
            },
            {
                "accepts": ["--spreadsheet-sum"],
                "description": "Add the sum of a quantity of the federation to the dictionary of a federated Excel workbook.",
                "usage": "infobim project --spreadsheet-sum --spreadsheet-path <workbook.xlsx> --ifc-class <class> --name-pattern <filter> --property <name> --property-set <name> [--unit <symbol>] [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    ACTION_FLAG: ClassVar[str] = "--spreadsheet-sum"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the command at the CLI routing stage."""
        if not args or args[0] != ProjectSpreadsheetSumCommand.COMPONENT:
            return False

        return ProjectSpreadsheetSumCommand._matches(args[1:])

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
        Add the sum and write the sheet.

        Raises:
            LookupError: the workbook is not federated.
            ValueError: the filter is empty, no element matches it, none that matches has the quantity, the quantity of an element is not a number, the dictionary has the sum already, or the unit is given for a quantity whose model has it.
        """
        context: Any = self._request.context
        project_path: Path = Path(RequiredParameter.of(context, self.PROJECT_PATH_KEY)).expanduser().resolve()

        file: str = SpreadsheetArguments.workbook(project_path, RequiredParameter.of(context, SpreadsheetArguments.PATH_KEY))
        ifc_class: str = RequiredParameter.of(context, "ifc_class")
        name_pattern: str = RequiredParameter.of(context, "spreadsheet_name_pattern")
        property_name: str = RequiredParameter.of(context, "spreadsheet_property")
        property_set: str = RequiredParameter.of(context, "spreadsheet_property_set")
        given: Any = RequiredParameter.optional(context, "spreadsheet_unit")
        FederatedSpreadsheets.find(project_path, file)
        # The sum is made before the entry is: a sum the federation cannot answer is never kept.
        terms, model_unit = SpreadsheetDictionary.terms_of(project_path, IfcElementIndex.read(project_path), ifc_class, name_pattern, property_set, property_name)
        unit: Any = SpreadsheetDictionary.chosen_unit(model_unit, given, property_name)
        total: float = sum(term["value"] or 0 for term in terms)
        index: int = FederatedSpreadsheets.add_sum(project_path, file, ifc_class, name_pattern, property_set, property_name, unit)
        SpreadsheetDictionary.write(project_path, file)
        row: int = index + SpreadsheetWorkbook.FIRST_ROW - 1

        return CommandResponse(
            title="Spreadsheet Sum Added",
            description=f"{SpreadsheetDictionary.sum_label(property_set, property_name, name_pattern)} ({ifc_class}) is {total}, in the row {row} of {file}.",
            content={"file": file, "row": row, "value": total, "unit": unit, "terms": terms},
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are the command: --spreadsheet-sum, --spreadsheet-path, --ifc-class, --name-pattern, --property and --property-set with a value, and optionally --unit and --global-id with a value."""
        return SpreadsheetArguments.matches(
            scoped_args,
            ProjectSpreadsheetSumCommand.ACTION_FLAG,
            required=(SpreadsheetArguments.PATH_FLAG, "--ifc-class", "--name-pattern", "--property", "--property-set"),
            optional=("--unit",),
        )
