from pathlib import Path
from typing import Any, ClassVar, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.project.adapter.contract import ProjectGuard
from infobim.project.plugin.machine.ifc_node_merge.machine import (
    IfcNodeMergeStateTransitionHandler,
)


class ProjectMergeFederatedCommand(CliCommandPort):
    """
    Join the federated elements under a node of the spatial hierarchy of an InfoBIM project in one IFC file.

    The node is a site, a building, a storey or a space, named by its GlobalId, ``--guid``; what is joined is every federated element
    under it. The project is the one ``--global-id`` selects, or the one the current directory is in. The command checks the
    project and runs the machine that joins the elements, which owns everything from there.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_merge_federated",
        logical_component="project",
        description="Join the federated elements under a node of the spatial hierarchy of an InfoBIM Project in one IFC file.",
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
                "accepts": ["--guid"],
                "valued": True,
                "parameter": "ifc_node_guid",
                "description": "The GlobalId of the site, building, storey or space whose federated elements are joined.",
                "type": "str",
            },
            {
                "accepts": ["--merge-federated"],
                "description": "Join the federated elements under the node in one IFC file.",
                "usage": "infobim project --merge-federated --guid <node-global-id> [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    MERGE_FLAG: ClassVar[str] = "--merge-federated"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    GUID_FLAG: ClassVar[str] = "--guid"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """
        Match the joining of the federated elements under a node at the CLI routing stage.
        """
        if not args or args[0] != ProjectMergeFederatedCommand.COMPONENT:
            return False

        return ProjectMergeFederatedCommand._matches(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        """
        Check that the arguments are a joining and that the project they select is an InfoBIM project.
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
        Run the machine that joins the federated elements.
        """
        return IfcNodeMergeStateTransitionHandler(context=self._request.context).execute()

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """
        Report whether these scoped args are --merge-federated, with --guid, with a value, and
        optionally --global-id with a value, in any order and none repeated.
        """
        remaining: List[str] = list(scoped_args)
        if remaining.count(ProjectMergeFederatedCommand.MERGE_FLAG) != 1:
            return False
        remaining.remove(ProjectMergeFederatedCommand.MERGE_FLAG)

        if len(remaining) % 2 != 0:
            return False
        flags: List[str] = remaining[0::2]
        values: List[str] = remaining[1::2]
        if len(set(flags)) != len(flags):
            return False
        required: List[str] = [ProjectMergeFederatedCommand.GUID_FLAG]
        if any(flag not in flags for flag in required):
            return False
        allowed: List[str] = [*required, ProjectMergeFederatedCommand.SELECTOR_FLAG]
        if any(flag not in allowed for flag in flags):
            return False

        return all(value.strip() and not value.startswith("--") for value in values)
