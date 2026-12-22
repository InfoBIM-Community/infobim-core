from pathlib import Path
from typing import Any, ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.ifc.adapter.element_classes import IfcElementClasses
from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.ifc.adapter.triple_model import IfcModelFromTriples
from infobim.project.adapter.contract import ProjectGuard
from infobim.project.plugin.check.is_federated_directory_ready.check import (
    federated_directory,
    main as check_federated_directory_ready,
)
from infobim.project.plugin.check.is_federated_directory_ready.hotfix import main as create_federated_directory


class ProjectFederateNewCommand(CliCommandPort):
    """
    Create a new element of an IFC class in the federation of an InfoBIM project.

    The element has a new GlobalId and no attribute but the class, and it is in no model of the project: it is a file of the
    federation (``payload/federated/<GlobalId>.ifc``), made as the federation of an element makes its own, and it is in the
    index of the federation with no place in the spatial hierarchy. The schema is the one of the elements of the class the
    federation already has; with none, it is the one the project declares, and then the class must be one an element can be
    made of in it (``infobim project --federate-new --list``), or the command fails. The directory of the federation is made when
    the project has none yet, as the federation of an element makes it.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_federate_new",
        logical_component="project",
        description="Create a new element of an IFC class in the federation of an InfoBIM Project.",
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
                "description": "The IFC class of the new element, such as IfcWall.",
                "type": "str",
            },
            {
                "accepts": ["--federate-new"],
                "description": "Create a new element of an IFC class in the federation of the project.",
                "usage": "infobim project --federate-new --ifc-class <IfcClass> [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    NEW_FLAG: ClassVar[str] = "--federate-new"
    CLASS_FLAG: ClassVar[str] = "--ifc-class"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"
    CLASS_KEY: ClassVar[str] = "ifc_class"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the creation of an element at the CLI routing stage."""
        if not args or args[0] != ProjectFederateNewCommand.COMPONENT:
            return False

        return ProjectFederateNewCommand._matches(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        """Check that the arguments are the creation and that the project they select is an InfoBIM project."""
        if not self._matches(self._request.command_args):
            return False

        project_path: Any = self._request.context.get_parameter_value(self.PROJECT_PATH_KEY)
        if not isinstance(project_path, str) or not project_path.strip():
            return False

        ProjectGuard.guard(Path(project_path).expanduser().resolve(), self._request.context.root_path)

        return True

    def run(self) -> CommandResponse:
        """
        Write the file of the new element to the federation and index it.

        Raises:
            LookupError: the federation has no element of the class, and the class is not one an element can be made of in the schema of the project.
            RuntimeError: the federation directory of the project is not there, and could not be made.
        """
        import ifcopenshell
        import ifcopenshell.guid

        project_path: Path = Path(str(self._request.context.get_parameter_value(self.PROJECT_PATH_KEY))).expanduser().resolve()
        ifc_class: str = str(self._request.context.get_parameter_value(self.CLASS_KEY))
        siblings: List[Dict[str, Any]] = [
            entry for entry in IfcElementIndex.read(project_path) if entry["ifc_class"] == ifc_class and entry["layout"] is None
        ]
        if siblings:
            schema: str = str(ifcopenshell.open(str(project_path / siblings[0]["file"])).schema_identifier)
        else:
            # The first element of a class: there is no file of the class to say the schema, so it is the one the project declares.
            schema = IfcElementClasses.schema_of(project_path)
            IfcElementClasses.require(schema, ifc_class)
        directory: Path = federated_directory(project_path)
        # The first element of a federation has no directory to be put in yet: it is made, as the federation of an element makes it.
        if check_federated_directory_ready(project_path=str(project_path)) != 0 and create_federated_directory(project_path=str(project_path)) != 0:
            raise RuntimeError(f"The federation directory {directory} of {project_path.name} is not there and could not be made.")

        model: Any = IfcModelFromTriples().create(project_path, schema)
        guid: str = ifcopenshell.guid.new()
        model.create_entity(ifc_class, GlobalId=guid)
        target: Path = directory / f"{guid}.ifc"
        model.write(str(target))
        entry: Dict[str, Any] = {
            "guid": guid,
            "name": None,
            "ifc_class": ifc_class,
            "file": target.resolve().relative_to(project_path).as_posix(),
            "layout": None,
            "phase": None,
            **{level: None for level in IfcElementIndex.LEVELS},
        }
        IfcElementIndex.add(project_path, entry)

        return CommandResponse(
            title="Federated Element Created",
            description=f"A new {ifc_class} with the GlobalId {guid} is in the federation of «{project_path.name}».",
            content={"element": entry},
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are --federate-new and --ifc-class with a value, and optionally --global-id with a value."""
        remaining: List[str] = list(scoped_args)
        if remaining.count(ProjectFederateNewCommand.NEW_FLAG) != 1:
            return False
        remaining.remove(ProjectFederateNewCommand.NEW_FLAG)
        if len(remaining) % 2 != 0:
            return False
        flags: List[str] = remaining[0::2]
        values: List[str] = remaining[1::2]
        if len(set(flags)) != len(flags) or ProjectFederateNewCommand.CLASS_FLAG not in flags:
            return False
        if any(flag not in (ProjectFederateNewCommand.CLASS_FLAG, ProjectFederateNewCommand.SELECTOR_FLAG) for flag in flags):
            return False

        return all(value.strip() and not value.startswith("--") for value in values)
