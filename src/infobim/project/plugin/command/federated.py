from pathlib import Path
from typing import Any, ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.ifc.adapter.term_labels import IfcTermLabels
from infobim.project.adapter.contract import ProjectGuard


class ProjectFederatedCommand(CliCommandPort):
    """
    List the elements of the federation of an InfoBIM project.

    The elements are the ones indexed in ``payload/triple/federated_elements.ttl`` (see ``IfcElementIndex``): each with its
    GlobalId, name, IFC class (and the names the IFC dictionary gives the class, by language), the file it is in, and the
    site, the building, the storey and the space it is in; a layout of a drawing also has the drawing and the layout it is
    (``layout``), and the other elements have none. The project is the one ``--global-id`` selects, or the one the
    current directory is in.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_federated",
        logical_component="project",
        description="List the federated elements of an InfoBIM Project.",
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
                "accepts": ["--federated"],
                "description": "List the federated elements of the project.",
                "usage": "infobim project --federated [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    FEDERATED_FLAG: ClassVar[str] = "--federated"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """
        Match the listing of the federated elements at the CLI routing stage.
        """
        if not args or args[0] != ProjectFederatedCommand.COMPONENT:
            return False

        return ProjectFederatedCommand._matches(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        """
        Check that the arguments are the listing and that the project they select is an InfoBIM project.
        """
        if not self._matches(self._request.command_args):
            return False

        project_path: Any = self._request.context.get_parameter_value(self.PROJECT_PATH_KEY)
        if not isinstance(project_path, str) or not project_path.strip():
            return False

        ProjectGuard.guard(
            Path(project_path).expanduser().resolve(),
            self._request.context.root_path,
        )

        return True

    def run(self) -> CommandResponse:
        """
        List the elements of the index, with the names of their classes.
        """
        project_path: Path = Path(str(self._request.context.get_parameter_value(self.PROJECT_PATH_KEY))).expanduser().resolve()
        elements: List[Dict[str, Any]] = [
            {**entry, "labels": IfcTermLabels.of_kind("class", entry["ifc_class"])} for entry in IfcElementIndex.read(project_path)
        ]

        return CommandResponse(
            title="Federated Elements",
            description=f"The project «{project_path.name}» has {len(elements)} federated element(s).",
            content={"elements": elements},
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """
        Report whether these scoped args are --federated, and optionally --global-id with a value.
        """
        remaining: List[str] = list(scoped_args)
        if remaining.count(ProjectFederatedCommand.FEDERATED_FLAG) != 1:
            return False
        remaining.remove(ProjectFederatedCommand.FEDERATED_FLAG)
        if not remaining:
            return True

        return len(remaining) == 2 and remaining[0] == ProjectFederatedCommand.SELECTOR_FLAG and bool(remaining[1].strip()) and not remaining[1].startswith("--")
