from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.ids.adapter.document import IdsDocument
from infobim.ids.adapter.evaluate import IdsEvaluation
from infobim.project.adapter.contract import ProjectGuard
from infobim.specification.adapter.files import SpecificationFiles
from infobim.specification.adapter.from_element import FromElement
from infobim.specification.plugin.command.routing import SpecificationRouting


class IdsCommand(CliCommandPort):
    """Validate, list, inspect, author and evaluate IDS files of a project."""

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="ids",
        logical_component="ids",
        description="Validate, list, author and evaluate Information Delivery Specification files.",
        arguments=[
            {"accepts": ["--global-id"], "valued": True, "parameter": "global_id", "description": "Select the project by the GlobalId of its IfcProject.", "type": "str"},
            {"accepts": ["--validate"], "valued": True, "parameter": "ids_path", "description": "Validate an IDS file against the IDS 1.0 schema.", "type": "str"},
            {"accepts": ["--list"], "description": "List the IDS files of the project."},
            {"accepts": ["--inspect"], "valued": True, "parameter": "ids_path", "description": "Read an IDS file as the JSON document the editor saves.", "type": "str"},
            {"accepts": ["--evaluate"], "valued": True, "parameter": "ids_path", "description": "Evaluate an IDS file against the federation or one IFC model.", "type": "str"},
            {"accepts": ["--create"], "valued": True, "parameter": "ids_path", "description": "Write a new IDS file from a JSON document.", "type": "str"},
            {"accepts": ["--update"], "valued": True, "parameter": "ids_path", "description": "Replace an IDS file with a JSON document.", "type": "str"},
            {"accepts": ["--from-element"], "description": "Propose applicability and requirements from one IFC element."},
            {"accepts": ["--document"], "valued": True, "parameter": "specification_document", "description": "JSON document of the IDS file.", "type": "str"},
            {"accepts": ["--ifc-model-path"], "valued": True, "parameter": "ifc_model_path", "description": "The one IFC model to evaluate, or that holds the element.", "type": "Path"},
            {"accepts": ["--federated"], "description": "Evaluate against the federated elements of the project."},
            {"accepts": ["--guid"], "valued": True, "parameter": "ifc_element_guid", "description": "GlobalId of the element used by --from-element.", "type": "str"},
        ],
    )

    COMPONENT: ClassVar[str] = "ids"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"
    OPERATIONS: ClassVar[Dict[str, Optional[str]]] = {
        "--validate": "path",
        "--list": None,
        "--inspect": "path",
        "--evaluate": "path",
        "--create": "path",
        "--update": "path",
        "--from-element": None,
    }
    VALUED: ClassVar[Tuple[str, ...]] = ("--document", "--ifc-model-path", "--guid")
    FLAGS: ClassVar[Tuple[str, ...]] = ("--federated",)

    @classmethod
    def accepts(cls, args: List[str]) -> bool:
        if not args or args[0] != cls.COMPONENT:
            return False
        return SpecificationRouting.parse(args[1:], cls.OPERATIONS, cls.VALUED, cls.FLAGS) is not None

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        parsed: Optional[Tuple[str, Dict[str, Optional[str]]]] = SpecificationRouting.parse(
            self._request.command_args, self.OPERATIONS, self.VALUED, self.FLAGS
        )
        if parsed is None:
            return False
        operation, values = parsed
        if operation == "--validate":
            return True
        project_path: Any = self._request.context.get_parameter_value(self.PROJECT_PATH_KEY)
        if not isinstance(project_path, str) or not project_path.strip():
            return False
        ProjectGuard.guard(Path(project_path).expanduser().resolve(), self._request.context.root_path)
        if operation in {"--create", "--update"} and not values.get("--document"):
            return False
        if operation == "--from-element" and not values.get("--guid"):
            return False
        if operation == "--evaluate" and (("--federated" in values) == bool(values.get("--ifc-model-path"))):
            return False
        return True

    def run(self) -> CommandResponse:
        parsed: Optional[Tuple[str, Dict[str, Optional[str]]]] = SpecificationRouting.parse(
            self._request.command_args, self.OPERATIONS, self.VALUED, self.FLAGS
        )
        if parsed is None:
            raise ValueError("The IDS command arguments are incomplete.")
        operation, values = parsed
        if operation == "--validate":
            path: Path = Path(str(values["--validate"])).expanduser()
            if not path.is_file():
                raise FileNotFoundError(f"{values['--validate']} is not an IDS file.")
            document: Dict[str, Any] = IdsDocument.validate_file(path)
            return CommandResponse(
                title="IDS Valid",
                description=f"The IDS file {path.name} is valid.",
                content={"path": str(path), "document": document},
            )
        project_path: Path = Path(str(self._request.context.get_parameter_value(self.PROJECT_PATH_KEY))).expanduser().resolve()
        if operation == "--list":
            files: List[Dict[str, str]] = SpecificationFiles.list(project_path, ".ids")
            listed: List[Dict[str, Any]] = []
            for item in files:
                entry: Dict[str, Any] = dict(item)
                try:
                    document = IdsDocument.read(project_path / item["path"])
                    entry["title"] = document["title"]
                    entry["specification_count"] = len(document["specifications"])
                    entry["valid"] = True
                except (ValueError, OSError) as error:
                    entry["valid"] = False
                    entry["error"] = str(error)
                listed.append(entry)
            return CommandResponse(
                title="IDS Files",
                description=f"The project «{project_path.name}» has {len(listed)} IDS file(s).",
                content={"files": listed},
            )
        if operation == "--inspect":
            path = SpecificationFiles.resolve(project_path, str(values["--inspect"]))
            document = IdsDocument.validate_file(path)
            return CommandResponse(
                title="IDS Document",
                description=f"The IDS file {path.name}.",
                content={"path": path.name, "document": document},
            )
        if operation in {"--create", "--update"}:
            requested: str = str(values[operation])
            path = SpecificationFiles.resolve(project_path, requested)
            if operation == "--create" and path.exists():
                raise FileExistsError(f"The IDS file {requested} already exists.")
            if operation == "--update" and not path.is_file():
                raise FileNotFoundError(f"The IDS file {requested} is not in the project.")
            document = IdsDocument.write(path, str(values["--document"]))
            return CommandResponse(
                title="IDS Written",
                description=f"The IDS file {path.name} is written.",
                content={"path": path.name, "document": document},
            )
        if operation == "--from-element":
            model: Optional[Path] = None
            if values.get("--ifc-model-path"):
                model = SpecificationFiles.resolve(project_path, str(values["--ifc-model-path"]))
            proposal: Dict[str, Any] = FromElement.propose(project_path, str(values["--guid"]), model)
            return CommandResponse(
                title="IDS From Element",
                description=f"Applicability proposed from {proposal['ifc_class']} {proposal['name'] or proposal['global_id']}.",
                content=proposal,
            )
        path = SpecificationFiles.resolve(project_path, str(values["--evaluate"]))
        result: Dict[str, Any] = IdsEvaluation.evaluate(
            project_path,
            path,
            federated="--federated" in values,
            model_path=values.get("--ifc-model-path"),
        )
        return CommandResponse(
            title="IDS Evaluation",
            description=f"{sum(item['matched_count'] for item in result['specifications'])} applicable element result(s) from {path.name}.",
            content=result,
        )
