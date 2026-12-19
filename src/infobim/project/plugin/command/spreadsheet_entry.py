from pathlib import Path
from typing import Any, ClassVar, Dict, List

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


class ProjectSpreadsheetEntryCommand(CliCommandPort):
    """
    Add an entry to the dictionary of a federated workbook: a value of a federated element, by the element and the property.
    The entry takes the row after the last of the sheet ``InfoBIM``, and keeps it until the entry is removed: the entries keep their rows, and
    what is written in the sheet by a person is put back when the sheet is written again. The element has to be in the
    federation and to have the property, and the dictionary cannot have the same value twice. The project is the one
    ``--global-id`` selects, or the one the current directory is in.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_spreadsheet_entry",
        logical_component="project",
        description="Add a value of the federation to the dictionary of a federated Excel workbook.",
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
                "accepts": ["--guid"],
                "valued": True,
                "parameter": "ifc_element_guid",
                "description": "The GlobalId of the federated element the value is of.",
                "type": "str",
            },
            {
                "accepts": ["--property"],
                "valued": True,
                "parameter": "spreadsheet_property",
                "description": "The property the value is of: an attribute of the element (GlobalId, Name or Tag), or a property of one of its property sets.",
                "type": "str",
            },
            {
                "accepts": ["--property-set"],
                "valued": True,
                "parameter": "spreadsheet_property_set",
                "description": "The property set of the property. Not given, the property is an attribute of the element.",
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
                "accepts": ["--spreadsheet-entry"],
                "description": "Add a value of the federation to the dictionary of a federated Excel workbook.",
                "usage": "infobim project --spreadsheet-entry --spreadsheet-path <workbook.xlsx> --guid <element-global-id> --property <name> [--property-set <name>] [--unit <symbol>] [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    ACTION_FLAG: ClassVar[str] = "--spreadsheet-entry"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the command at the CLI routing stage."""
        if not args or args[0] != ProjectSpreadsheetEntryCommand.COMPONENT:
            return False

        return ProjectSpreadsheetEntryCommand._matches(args[1:])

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
        Add the entry and write the sheet.

        Raises:
            LookupError: the workbook is not federated, the element is not in the federation, or it has not the property.
            ValueError: the dictionary has the value already, or the unit is given for an attribute or for a value whose model has it.
        """
        context: Any = self._request.context
        project_path: Path = Path(RequiredParameter.of(context, self.PROJECT_PATH_KEY)).expanduser().resolve()
        import ifcopenshell

        file: str = SpreadsheetArguments.workbook(project_path, RequiredParameter.of(context, SpreadsheetArguments.PATH_KEY))
        guid: str = RequiredParameter.of(context, "ifc_element_guid")
        property_name: str = RequiredParameter.of(context, "spreadsheet_property")
        property_set: Any = RequiredParameter.optional(context, "spreadsheet_property_set")
        given: Any = RequiredParameter.optional(context, "spreadsheet_unit")
        FederatedSpreadsheets.find(project_path, file)
        holders: List[Dict[str, Any]] = [entry for entry in IfcElementIndex.read(project_path) if entry["guid"] == guid]
        if len(holders) != 1:
            raise LookupError(f"The federation has {len(holders)} elements with the GlobalId {guid}, and it has to have exactly one.")
        # The property is checked before the entry is made: an entry the element cannot answer is never kept.
        model: Any = ifcopenshell.open(str(project_path / holders[0]["file"]))
        element: Any = model.by_guid(guid)
        value: Any = SpreadsheetDictionary.value_of(element, property_set, property_name, (project_path / holders[0]["file"]).parent)
        if property_set is None and given is not None:
            raise ValueError(f"The attribute {property_name} has no unit: do not give one.")
        unit: Any = SpreadsheetDictionary.chosen_unit(SpreadsheetDictionary.unit_of(element, property_set, property_name, (project_path / holders[0]["file"]).parent), given, property_name)
        index: int = FederatedSpreadsheets.add_entry(project_path, file, guid, holders[0]["ifc_class"], property_set, property_name, unit)
        SpreadsheetDictionary.write(project_path, file)

        return CommandResponse(
            title="Spreadsheet Entry Added",
            description=f"The value of {SpreadsheetDictionary.label_of(property_set, property_name)} of {guid} is in the row {index + SpreadsheetWorkbook.FIRST_ROW - 1} of {file}.",
            content={"file": file, "row": index + SpreadsheetWorkbook.FIRST_ROW - 1, "guid": guid, "value": value, "unit": unit},
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are the command: --spreadsheet-entry, --spreadsheet-path, --guid and --property with a value, and optionally --property-set, --unit and --global-id with a value."""
        return SpreadsheetArguments.matches(scoped_args, ProjectSpreadsheetEntryCommand.ACTION_FLAG, required=(SpreadsheetArguments.PATH_FLAG, "--guid", "--property"), optional=("--property-set", "--unit"))
