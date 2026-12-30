from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.drawing.adapter.sheet_template import SheetTemplateStore
from infobim.drawing.plugin.machine.sheet_template_register.machine import (
    SheetTemplateRegisterStateTransitionHandler,
)
from infobim.project.adapter.contract import ProjectGuard


class DrawingSheetTemplateCommand(CliCommandPort):
    """
    Register and list the sheet templates of a project.

    A template is a SheetTemplate entity: a clean DXF with the frame and the
    title block, the paper size, and the ATTDEF tags read from the file.
    There is no Federate action: a sheet is created from the template later.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="drawing_sheet_template",
        logical_component="drawing",
        description="Register or list the DXF sheet templates of an InfoBIM project.",
        arguments=[
            {"accepts": ["--global-id"], "valued": True, "parameter": "global_id", "description": "Select the project by the GlobalId of its IfcProject.", "type": "str"},
            {"accepts": ["--sheet-template"], "description": "Work with the sheet templates of the project."},
            {"accepts": ["--list"], "description": "List the sheet templates of the project."},
            {"accepts": ["--register"], "valued": True, "parameter": "sheet_template_drawing", "description": "DXF file of the template to register.", "type": "str"},
            {"accepts": ["--name"], "valued": True, "parameter": "sheet_template_name", "description": "Name of the template.", "type": "str"},
            {"accepts": ["--paper-size"], "valued": True, "parameter": "sheet_template_paper_size", "description": "Paper size of the template: A0, A1, A2, A3 or A4.", "type": "str"},
        ],
        examples=[
            {
                "description": "Register an A3 template",
                "command": "infobim drawing --sheet-template --register template.dxf --name \"A3 title block\" --paper-size A3",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "drawing"
    FLAG: ClassVar[str] = "--sheet-template"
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
        project_path: Path = Path(str(self._request.context.get_parameter_value(self.PROJECT_PATH_KEY))).expanduser().resolve()
        if mode == "list":
            templates: List[Dict[str, Any]] = SheetTemplateStore.list(project_path)
            return CommandResponse(
                title="Sheet Templates",
                description=f"The project «{project_path.name}» has {len(templates)} sheet template(s).",
                content={"templates": templates},
            )

        result: Dict[str, Any] = SheetTemplateRegisterStateTransitionHandler(self._request.context).execute()
        template: Dict[str, Any] = result["template"]
        return CommandResponse(
            title="Sheet Template Registered",
            description=f"The sheet template «{template['name']}» is registered.",
            content={"template": template},
        )

    @classmethod
    def _mode(cls, scoped_args: List[str]) -> Optional[str]:
        remaining: List[str] = list(scoped_args)
        if remaining.count(cls.FLAG) != 1:
            return None
        remaining.remove(cls.FLAG)
        selector: Optional[str] = None
        if "--global-id" in remaining:
            index: int = remaining.index("--global-id")
            if index + 1 >= len(remaining) or remaining[index + 1].startswith("--"):
                return None
            selector = remaining[index + 1]
            del remaining[index:index + 2]
        if remaining == ["--list"]:
            return "list"
        values: Dict[str, str] = {}
        if len(remaining) % 2 != 0:
            return None
        flags: Tuple[str, ...] = ("--register", "--name", "--paper-size")
        for flag, value in zip(remaining[0::2], remaining[1::2]):
            if flag not in flags or flag in values or not value.strip() or value.startswith("--"):
                return None
            values[flag] = value
        if set(values) != set(flags):
            return None
        return "register"
