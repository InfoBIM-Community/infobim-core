from pathlib import Path
from typing import Any, ClassVar, Dict, List, Tuple

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.project.adapter.contract import ProjectGuard
from infobim.project.plugin.machine.federation_place_create.machine import FederationPlaceCreateStateTransitionHandler


class ProjectFederateNewPlaceCommand(CliCommandPort):
    """
    Create a site, a building or a storey in the federation of an InfoBIM project.

    The place is a file of the federation (``payload/federated/<GlobalId>.ifc``) with the place as part of the IfcProject, and it is
    in the index of the federation. A storey is placed at its elevation, in metres, and is also in the index of the storeys, which is
    where a layout of a drawing is federated to. A building is created in a site and a storey in a building, named by ``--parent``, and
    the index says the places they are in. The creation is the ``federation_place_create`` statechart.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_federate_new_place",
        logical_component="project",
        description="Create a site, a building or a storey in the federation of an InfoBIM Project.",
        arguments=[
            {"accepts": ["--global-id"], "valued": True, "parameter": "global_id", "description": "Select the project by the GlobalId carried by its IfcProject. When omitted, resolve the project from the current working directory.", "type": "str"},
            {"accepts": ["--ifc-class"], "valued": True, "parameter": "ifc_class", "description": "IfcSite, IfcBuilding or IfcBuildingStorey.", "type": "str"},
            {"accepts": ["--name"], "valued": True, "parameter": "element_name", "description": "The name of the place.", "type": "str"},
            {"accepts": ["--elevation"], "valued": True, "parameter": "element_elevation", "description": "The height of a new IfcBuildingStorey, in metres.", "type": "str"},
            {"accepts": ["--parent"], "valued": True, "parameter": "place_parent", "description": "The GlobalId of the IfcSite a new building is in, or of the IfcBuilding a new storey is in.", "type": "str"},
            {
                "accepts": ["--federate-new-place"],
                "description": "Create a site, a building or a storey in the federation of the project.",
                "usage": "infobim project --federate-new-place --ifc-class <IfcSite|IfcBuilding|IfcBuildingStorey> --name <name> [--parent <global-id>] [--elevation <metres>] [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    NEW_FLAG: ClassVar[str] = "--federate-new-place"
    REQUIRED_FLAGS: ClassVar[Tuple[str, ...]] = ("--ifc-class", "--name")
    OPTIONAL_FLAGS: ClassVar[Tuple[str, ...]] = ("--parent", "--elevation", "--global-id")
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @classmethod
    def accepts(cls, args: List[str]) -> bool:
        """Match the creation of a place at the CLI routing stage."""
        if not args or args[0] != cls.COMPONENT:
            return False

        return cls._matches(args[1:])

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
        """Walk the statechart that creates the place and tell what was created."""
        result: Dict[str, Any] = FederationPlaceCreateStateTransitionHandler(self._request.context).execute()
        entry: Dict[str, Any] = result["element"]

        return CommandResponse(
            title="Federated Place Created",
            description=f"The {entry['ifc_class']} «{entry['name']}» is in the federation.",
            content={"element": entry},
        )

    @classmethod
    def _matches(cls, scoped_args: List[str]) -> bool:
        """Whether these scoped args are --federate-new-place with --ifc-class and --name, and optionally --parent, --elevation and --global-id."""
        remaining: List[str] = list(scoped_args)
        if remaining.count(cls.NEW_FLAG) != 1:
            return False
        remaining.remove(cls.NEW_FLAG)
        if len(remaining) % 2 != 0:
            return False
        flags: List[str] = remaining[0::2]
        values: List[str] = remaining[1::2]
        if len(set(flags)) != len(flags) or any(flag not in flags for flag in cls.REQUIRED_FLAGS):
            return False
        if any(flag not in cls.REQUIRED_FLAGS + cls.OPTIONAL_FLAGS for flag in flags):
            return False

        return all(value.strip() and not value.startswith("--") for value in values)
