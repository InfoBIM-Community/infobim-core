from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.project.adapter.contract import ProjectGuard
from infobim.project.domain.model.contract import ProjectContract
from infobim.project.plugin.command.federated_entities import ProjectFederatedEntitiesCommand


class ProjectFederatedExportCommand(CliCommandPort):
    """
    Export the federated elements of one IFC class as an Excel workbook: ``infobim project --federated-export --ifc-class <IfcClass> --language <tag>``.

    The workbook is what the table of the class shows: one row for each element and one column for each field of the group
    that ``--federated-entities`` answers (the ones of the facade of IfcElement, then each property of each property set some element has),
    headed with the names the facade and the IFC dictionary give in the language of ``--language``. It is written, whole every time, in the cache of the project
    (``.__infobim__/cache/export/<IfcClass>.xlsx``), and the answer says where, as the export of the annotations does, so the application can hand it over.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_federated_export",
        logical_component="project",
        description="Export the federated elements of an IFC class as an Excel workbook.",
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
                "accepts": ["--ifc-class"],
                "valued": True,
                "parameter": "ifc_class",
                "description": "The IFC class of the elements, such as IfcWall.",
                "type": "str",
            },
            {
                "accepts": ["--language"],
                "valued": True,
                "parameter": "export_language",
                "description": "Language of the headings of the workbook (en, pt-br, es-es).",
                "type": "str",
            },
            {
                "accepts": ["--federated-export"],
                "description": "Export the federated elements of an IFC class as an Excel workbook.",
                "usage": "infobim project --federated-export --ifc-class <IfcClass> --language <tag> [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    EXPORT_FLAG: ClassVar[str] = "--federated-export"
    CLASS_FLAG: ClassVar[str] = "--ifc-class"
    LANGUAGE_FLAG: ClassVar[str] = "--language"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"
    CLASS_KEY: ClassVar[str] = "ifc_class"
    LANGUAGE_KEY: ClassVar[str] = "export_language"
    EXPORT_DIRECTORY_NAME: ClassVar[str] = "export"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the export of a class at the CLI routing stage."""
        if not args or args[0] != ProjectFederatedExportCommand.COMPONENT:
            return False

        return ProjectFederatedExportCommand._matches(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        """Check that the arguments are the export and that the project they select is an InfoBIM project."""
        if not self._matches(self._request.command_args):
            return False

        project_path: Any = self._request.context.get_parameter_value(self.PROJECT_PATH_KEY)
        if not isinstance(project_path, str) or not project_path.strip():
            return False

        ProjectGuard.guard(Path(project_path).expanduser().resolve(), self._request.context.root_path)

        return True

    def run(self) -> CommandResponse:
        """
        Write the workbook of the class in the cache of the project, and answer where it is.

        Raises:
            LookupError: the group of the class cannot be made (see ``ProjectFederatedEntitiesCommand.group_of``), or a name is missing in the language.
        """
        project_path: Path = Path(str(self._request.context.get_parameter_value(self.PROJECT_PATH_KEY))).expanduser().resolve()
        ifc_class: str = str(self._request.context.get_parameter_value(self.CLASS_KEY))
        language: str = str(self._request.context.get_parameter_value(self.LANGUAGE_KEY)).strip().lower()
        group: Dict[str, Any] = ProjectFederatedEntitiesCommand.group_of(project_path, ifc_class)

        headings: List[str]
        rows: List[List[str]]
        headings, rows = self._table(group, language)
        target: Path = project_path / ProjectContract.DATASET_NAME / ProjectContract.CACHE_DIRECTORY_NAME / self.EXPORT_DIRECTORY_NAME / f"{ifc_class}.xlsx"
        target.parent.mkdir(parents=True, exist_ok=True)
        self._write(target, self._sheet_title(group, language), headings, rows)

        return CommandResponse(
            title="Federated Elements Exported",
            description=f"Exported {len(rows)} federated element(s) of {ifc_class} to Excel.",
            content={
                "format": "excel",
                "ifc_class": ifc_class,
                "items": len(rows),
                "path": str(target),
                "relative_path": target.relative_to(project_path).as_posix(),
                "bytes": target.stat().st_size,
            },
        )

    @staticmethod
    def _named(labels: Dict[str, str], language: str, what: str) -> str:
        """The name in the language, else in its base language, else in English; an error when there is none."""
        name: Optional[str] = labels.get(language) or labels.get(language.split("-")[0]) or labels.get("en")
        if not name:
            raise LookupError(f"{what} has no name in {language}.")

        return name

    @classmethod
    def _sheet_title(cls, group: Dict[str, Any], language: str) -> str:
        """The name of the class in the language, which Excel limits to 31 characters and some characters."""
        title: str = cls._named(group["labels"], language, f"The class {group['title']}") if group["labels"] else str(group["title"])
        return "".join("_" if character in '[]:*?/\\' else character for character in title)[:31]

    @classmethod
    def _table(cls, group: Dict[str, Any], language: str) -> Tuple[List[str], List[List[str]]]:
        """
        The headings and the rows of the table of the group: a column for each field some element has, in the order the elements first have them. A field of a
        property set is headed ``<set> / <property>``, with the names the IFC dictionary gives, or the names the model gives when it gives none.
        """
        columns: List[Tuple[str, str]] = []
        headings: Dict[Tuple[str, str], str] = {}
        for item in group["items"]:
            for field in item["fields"]:
                key: Tuple[str, str] = (str(field.get("group", "")), str(field["name"]))
                if key in headings:
                    continue
                columns.append(key)
                label: str = cls._named(field["labels"], language, f"The field {field['name']}") if field["labels"] or not field.get("group") else str(field["name"])
                if field.get("group"):
                    set_label: str = cls._named(field["groupLabels"], language, f"The property set {field['group']}") if field.get("groupLabels") else str(field["group"])
                    label = f"{set_label} / {label}"
                headings[key] = label

        rows: List[List[str]] = []
        for item in group["items"]:
            values: Dict[Tuple[str, str], str] = {
                (str(field.get("group", "")), str(field["name"])): ", ".join(str(value) for value in field["values"])
                for field in item["fields"]
            }
            rows.append([values.get(key, "") for key in columns])

        return [headings[key] for key in columns], rows

    @staticmethod
    def _write(target: Path, title: str, headings: List[str], rows: List[List[str]]) -> None:
        """The workbook: one sheet, the headings in bold on a filled first row that stays in view, the rows under it, a filter on every column."""
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter

        workbook: Any = Workbook()
        sheet: Any = workbook.active
        sheet.title = title
        sheet.append(headings)
        for row in rows:
            sheet.append(row)
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E79")
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        for position, heading in enumerate(headings, start=1):
            width: int = max([len(heading)] + [len(row[position - 1]) for row in rows])
            sheet.column_dimensions[get_column_letter(position)].width = min(max(width + 2, 10), 60)
        sheet.freeze_panes = "A2"
        if rows:
            sheet.auto_filter.ref = sheet.dimensions
        workbook.save(str(target))

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are --federated-export, --ifc-class and --language with a value, and optionally --global-id with a value."""
        remaining: List[str] = list(scoped_args)
        if remaining.count(ProjectFederatedExportCommand.EXPORT_FLAG) != 1:
            return False
        remaining.remove(ProjectFederatedExportCommand.EXPORT_FLAG)
        if len(remaining) % 2 != 0:
            return False
        flags: List[str] = remaining[0::2]
        values: List[str] = remaining[1::2]
        required: List[str] = [ProjectFederatedExportCommand.CLASS_FLAG, ProjectFederatedExportCommand.LANGUAGE_FLAG]
        if len(set(flags)) != len(flags) or any(flag not in flags for flag in required):
            return False
        if any(flag not in required + [ProjectFederatedExportCommand.SELECTOR_FLAG] for flag in flags):
            return False

        return all(value.strip() and not value.startswith("--") for value in values)
