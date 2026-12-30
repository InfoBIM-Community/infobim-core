import json
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.drawing.adapter.drawing_sheet import DrawingSheet
from infobim.drawing.adapter.sheet_index import DrawingSheetIndex
from infobim.drawing.plugin.machine.sheet_create.machine import SheetCreateStateTransitionHandler
from infobim.drawing.plugin.machine.sheet_generate.machine import SheetGenerateStateTransitionHandler
from infobim.project.adapter.contract import ProjectGuard


class DrawingSheetCommand(CliCommandPort):
    """
    Create, fill and generate drawing sheets of a project.

    A sheet lives in the federated IFC. One template can generate many sheets.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="drawing_sheet",
        logical_component="drawing",
        description="Create, inspect, fill or generate a drawing sheet of an InfoBIM project.",
        arguments=[
            {"accepts": ["--global-id"], "valued": True, "parameter": "global_id", "description": "Select the project by the GlobalId of its IfcProject.", "type": "str"},
            {"accepts": ["--drawing-sheet"], "description": "Work with the drawing sheets of the project."},
            {"accepts": ["--list"], "description": "List the drawing sheets of the federation."},
            {"accepts": ["--create"], "description": "Create a sheet from a template."},
            {"accepts": ["--template"], "valued": True, "parameter": "sheet_template_id", "description": "Global id of the sheet template.", "type": "str"},
            {"accepts": ["--number"], "valued": True, "parameter": "sheet_number", "description": "Sheet number.", "type": "str"},
            {"accepts": ["--title"], "valued": True, "parameter": "sheet_title", "description": "Sheet title.", "type": "str"},
            {"accepts": ["--discipline"], "valued": True, "parameter": "sheet_discipline", "description": "Discipline of the sheet.", "type": "str"},
            {"accepts": ["--revision"], "valued": True, "parameter": "sheet_revision", "description": "Revision of the sheet.", "type": "str"},
            {"accepts": ["--scale"], "valued": True, "parameter": "sheet_scale", "description": "Scale of the sheet, such as 1:100.", "type": "str"},
            {"accepts": ["--guid"], "valued": True, "parameter": "sheet_guid", "description": "GlobalId of the sheet.", "type": "str"},
            {"accepts": ["--inspect"], "description": "Inspect one sheet."},
            {"accepts": ["--update"], "valued": True, "parameter": "sheet_update", "description": "JSON object of sheet fields and title block values.", "type": "str"},
            {"accepts": ["--generate"], "description": "Write the filled DXF of the sheet."},
            {"accepts": ["--output"], "valued": True, "parameter": "sheet_output", "description": "Path of the generated DXF.", "type": "str"},
        ],
    )

    COMPONENT: ClassVar[str] = "drawing"
    FLAG: ClassVar[str] = "--drawing-sheet"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @classmethod
    def accepts(cls, args: List[str]) -> bool:
        if not args or args[0] != cls.COMPONENT:
            return False
        return cls._mode(args[1:]) is not None

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        if self._mode(self._request.command_args) is None:
            return False
        project_path: Any = self._request.context.get_parameter_value(self.PROJECT_PATH_KEY)
        if not isinstance(project_path, str) or not project_path.strip():
            return False
        ProjectGuard.guard(Path(project_path).expanduser().resolve(), self._request.context.root_path)
        return True

    def run(self) -> CommandResponse:
        mode: str = self._mode(self._request.command_args) or ""
        context: Any = self._request.context
        project_path: Path = Path(str(context.get_parameter_value(self.PROJECT_PATH_KEY))).expanduser().resolve()
        if mode == "list":
            sheets: List[Dict[str, Any]] = DrawingSheetIndex.read(project_path)
            return CommandResponse(
                title="Drawing Sheets",
                description=f"The project «{project_path.name}» has {len(sheets)} drawing sheet(s).",
                content={"sheets": sheets},
            )
        if mode == "create":
            result: Dict[str, Any] = SheetCreateStateTransitionHandler(context).execute()
            sheet: Dict[str, Any] = result["sheet"]
            return CommandResponse(
                title="Drawing Sheet Created",
                description=f"The sheet «{sheet['name']}» is in the federation.",
                content={"sheet": sheet},
            )
        guid: str = str(context.get_parameter_value("sheet_guid"))
        if mode == "inspect":
            sheet = DrawingSheet.inspect(project_path, guid)
            return CommandResponse(
                title="Drawing Sheet",
                description=f"The sheet {guid}.",
                content={"sheet": sheet},
            )
        if mode == "update":
            raw: str = str(context.get_parameter_value("sheet_update"))
            try:
                changes: Any = json.loads(raw)
            except json.JSONDecodeError as error:
                raise ValueError(f"The sheet update is not a JSON object: {error}") from error
            if not isinstance(changes, dict):
                raise ValueError("The sheet update is a JSON object of field and value.")
            sheet = DrawingSheet.update(project_path, guid, changes)
            return CommandResponse(
                title="Drawing Sheet Updated",
                description=f"The sheet {guid} is updated.",
                content={"sheet": sheet},
            )
        result = SheetGenerateStateTransitionHandler(context).execute()
        sheet = result["sheet"]
        return CommandResponse(
            title="Drawing Sheet Generated",
            description=f"The filled DXF of the sheet {guid} is written.",
            content={"sheet": sheet},
        )

    @classmethod
    def _mode(cls, scoped_args: List[str]) -> Optional[str]:
        remaining: List[str] = list(scoped_args)
        if remaining.count(cls.FLAG) != 1:
            return None
        remaining.remove(cls.FLAG)
        if "--global-id" in remaining:
            index: int = remaining.index("--global-id")
            if index + 1 >= len(remaining) or remaining[index + 1].startswith("--"):
                return None
            del remaining[index:index + 2]
        if remaining == ["--list"]:
            return "list"
        parsed: Dict[str, Optional[str]] = {}
        index = 0
        valued = {
            "--template", "--number", "--title", "--discipline", "--revision", "--scale",
            "--guid", "--update", "--output",
        }
        flags = {"--create", "--inspect", "--generate"}
        while index < len(remaining):
            token: str = remaining[index]
            if token in flags:
                if token in parsed:
                    return None
                parsed[token] = None
                index += 1
                continue
            if token in valued:
                if token in parsed or index + 1 >= len(remaining) or remaining[index + 1].startswith("--"):
                    return None
                parsed[token] = remaining[index + 1]
                index += 2
                continue
            return None
        if "--create" in parsed and set(parsed) == {
            "--create", "--template", "--number", "--title", "--discipline", "--revision", "--scale"
        }:
            return "create"
        if "--inspect" in parsed and set(parsed) == {"--inspect", "--guid"}:
            return "inspect"
        if "--update" in parsed and set(parsed) == {"--guid", "--update"}:
            return "update"
        if "--generate" in parsed and set(parsed) <= {"--generate", "--guid", "--output"} and {"--generate", "--guid"} <= set(parsed):
            return "generate"
        return None
