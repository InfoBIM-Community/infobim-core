from pathlib import Path
from typing import Any, ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.ifc.adapter.class_description import IfcClassDescription
from infobim.ifc.adapter.element_classes import IfcElementClasses
from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.project.adapter.contract import ProjectGuard


class ProjectFederatedColumnsCommand(CliCommandPort):
    """
    List the property sets, and the properties of each, that apply to an IFC class: the columns a table of its federated
    elements can add. The schema is the one of the federated elements of the class, or the one the project declares.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_federated_columns",
        logical_component="project",
        description="List the property sets and properties a table of an IFC class can add as columns.",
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
                "accepts": ["--federated-columns"],
                "description": "List the property sets and properties a table of an IFC class can add as columns.",
                "usage": "infobim project --federated-columns --ifc-class <IfcClass> [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    COLUMNS_FLAG: ClassVar[str] = "--federated-columns"
    CLASS_FLAG: ClassVar[str] = "--ifc-class"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"
    CLASS_KEY: ClassVar[str] = "ifc_class"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the listing of a class at the CLI routing stage."""
        if not args or args[0] != ProjectFederatedColumnsCommand.COMPONENT:
            return False

        return ProjectFederatedColumnsCommand._matches(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        """Check that the arguments are the listing and that the project they select is an InfoBIM project."""
        if not self._matches(self._request.command_args):
            return False

        project_path: Any = self._request.context.get_parameter_value(self.PROJECT_PATH_KEY)
        if not isinstance(project_path, str) or not project_path.strip():
            return False

        ProjectGuard.guard(Path(project_path).expanduser().resolve(), self._request.context.root_path)

        return True

    def run(self) -> CommandResponse:
        """
        The property sets that apply to the class, each with its properties.

        Raises:
            LookupError: the class is not one an element can be made of in the schema of the project.
        """
        import ifcopenshell

        project_path: Path = Path(str(self._request.context.get_parameter_value(self.PROJECT_PATH_KEY))).expanduser().resolve()
        ifc_class: str = str(self._request.context.get_parameter_value(self.CLASS_KEY))
        entries: List[Dict[str, Any]] = [
            entry for entry in IfcElementIndex.read(project_path) if entry["ifc_class"] == ifc_class and entry["layout"] is None
        ]
        if entries:
            schema: str = str(ifcopenshell.open(str(project_path / entries[0]["file"])).schema)
        else:
            # No file of the class says the schema: it is the one the project declares, and the class must be one an element can be made of in it.
            schema = IfcElementClasses.schema_of(project_path)
            IfcElementClasses.require(schema, ifc_class)
        description: Dict[str, Any] = IfcClassDescription.read(ifc_class, schema)
        sets: List[Dict[str, Any]] = [
            {
                "name": item["name"],
                "labels": item["labels"],
                "properties": [{"name": prop["name"], "labels": prop["labels"]} for prop in item["properties"]],
            }
            for item in description["property_sets"]
        ]
        return CommandResponse(
            title="Federated Columns",
            description=f"The class {ifc_class} has {len(sets)} property set(s) that can be added as columns.",
            content={"ifc_class": ifc_class, "sets": sets},
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are --federated-entities and --ifc-class with a value, and optionally --global-id with a value."""
        remaining: List[str] = list(scoped_args)
        if remaining.count(ProjectFederatedColumnsCommand.COLUMNS_FLAG) != 1:
            return False
        remaining.remove(ProjectFederatedColumnsCommand.COLUMNS_FLAG)
        if len(remaining) % 2 != 0:
            return False
        flags: List[str] = remaining[0::2]
        values: List[str] = remaining[1::2]
        if len(set(flags)) != len(flags) or ProjectFederatedColumnsCommand.CLASS_FLAG not in flags:
            return False
        if any(flag not in (ProjectFederatedColumnsCommand.CLASS_FLAG, ProjectFederatedColumnsCommand.SELECTOR_FLAG) for flag in flags):
            return False

        return all(value.strip() and not value.startswith("--") for value in values)
