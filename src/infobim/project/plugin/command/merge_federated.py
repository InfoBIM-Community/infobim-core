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
from infobim.project.plugin.machine.ifc_node_merge.scope import IfcNodeMergeScope


class ProjectMergeFederatedCommand(CliCommandPort):
    """
    Join the federated elements of a part of the federation of an InfoBIM project in one IFC file.

    The part is what the tree of the federation shows under one of its rows. A node of the spatial hierarchy, a site, a building, a
    storey or a space, named by its GlobalId, ``--guid``, has every federated element under it; ``--direct`` narrows that to the
    elements the node is the last place of (the ones of a storey that are in none of its spaces), and with no ``--guid`` it is
    the elements that are in no place at all. ``--ifc-class`` narrows what is found to the elements of one IFC class, and ``--phase`` (or ``--no-phase``) to
    the elements of one phase (the ``Status`` of their common property set), or to those that have none; with no other scope, it is every element of the phase. The project
    is the one ``--global-id`` selects, or the one the current directory is in. The command checks the project and runs the machine
    that joins the elements, which owns everything from there.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_merge_federated",
        logical_component="project",
        description="Join the federated elements under a node of the spatial hierarchy of an InfoBIM Project, or those of it in one IFC class, in one IFC file.",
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
                "accepts": ["--ifc-class"],
                "valued": True,
                "parameter": "ifc_class",
                "description": "Join only the federated elements of this IFC class, such as IfcBeam.",
                "type": "str",
            },
            {
                "accepts": ["--direct"],
                "valued": False,
                "description": (
                    "Join only the elements that the node is the last place of, and not those of the places under it; "
                    "with no --guid, the elements that are in no place at all."
                ),
            },
            {
                "accepts": ["--phase"],
                "valued": True,
                "parameter": "ifc_phase",
                "description": "Join only the federated elements of this phase (the Status of their common property set), such as NEW; with no --guid and no --direct, every element of the phase.",
                "type": "str",
            },
            {
                "accepts": ["--no-phase"],
                "valued": False,
                "description": "Join only the federated elements that have no phase; with no --guid and no --direct, every one of them.",
            },
            {
                "accepts": ["--elements"],
                "valued": True,
                "parameter": "ifc_elements",
                "description": "Join the federated elements with these GlobalIds, separated by a vertical bar, and only them; it takes no --guid, --ifc-class or --direct.",
                "type": "str",
            },
            {
                "accepts": ["--merge-federated"],
                "description": "Join the federated elements under the node, or those of it in one class, in one IFC file.",
                "usage": (
                    "infobim project --merge-federated (--guid <node-global-id> [--direct] | --direct | --phase <value> | --no-phase | --elements <id|id...>) "
                    "[--ifc-class <IfcClass>] [--phase <value> | --no-phase] [--global-id <project-global-id>]"
                ),
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    MERGE_FLAG: ClassVar[str] = "--merge-federated"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    GUID_FLAG: ClassVar[str] = "--guid"
    CLASS_FLAG: ClassVar[str] = "--ifc-class"
    DIRECT_FLAG: ClassVar[str] = "--direct"
    ELEMENTS_FLAG: ClassVar[str] = "--elements"
    PHASE_FLAG: ClassVar[str] = "--phase"
    NO_PHASE_FLAG: ClassVar[str] = "--no-phase"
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
        Run the machine that joins the federated elements, with the scope of this run in the context.

        The context is kept between runs, so a flag this run does not have is not left with the value an earlier run gave it:
        it would join what nobody asked for. ``--direct`` and ``--no-phase`` have no value, so the context does not get them from the arguments.
        """
        context: Any = self._request.context
        args: List[str] = self._request.command_args
        flag: str
        key: str
        for flag, key in (
            (self.GUID_FLAG, IfcNodeMergeScope.NODE_KEY),
            (self.CLASS_FLAG, IfcNodeMergeScope.CLASS_KEY),
            (self.ELEMENTS_FLAG, IfcNodeMergeScope.ELEMENTS_KEY),
            (self.PHASE_FLAG, IfcNodeMergeScope.PHASE_KEY),
        ):
            if flag in args:
                context.set_parameter_value(key, args[args.index(flag) + 1])
            else:
                context.delete_parameter(key)
        context.set_parameter_value(IfcNodeMergeScope.DIRECT_KEY, self.DIRECT_FLAG in args)
        context.set_parameter_value(IfcNodeMergeScope.NO_PHASE_KEY, self.NO_PHASE_FLAG in args)

        return IfcNodeMergeStateTransitionHandler(context=context).execute()

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """
        Report whether these scoped args are --merge-federated, with a scope (--guid with a value, or --direct, or both),
        optionally --ifc-class and --global-id with values, in any order and none repeated.
        """
        remaining: List[str] = list(scoped_args)
        if remaining.count(ProjectMergeFederatedCommand.MERGE_FLAG) != 1:
            return False
        remaining.remove(ProjectMergeFederatedCommand.MERGE_FLAG)

        direct: int = remaining.count(ProjectMergeFederatedCommand.DIRECT_FLAG)
        if direct > 1:
            return False
        if direct:
            remaining.remove(ProjectMergeFederatedCommand.DIRECT_FLAG)
        no_phase: int = remaining.count(ProjectMergeFederatedCommand.NO_PHASE_FLAG)
        if no_phase > 1:
            return False
        if no_phase:
            remaining.remove(ProjectMergeFederatedCommand.NO_PHASE_FLAG)

        if len(remaining) % 2 != 0:
            return False
        flags: List[str] = remaining[0::2]
        values: List[str] = remaining[1::2]
        if len(set(flags)) != len(flags):
            return False
        allowed: List[str] = [
            ProjectMergeFederatedCommand.GUID_FLAG,
            ProjectMergeFederatedCommand.CLASS_FLAG,
            ProjectMergeFederatedCommand.SELECTOR_FLAG,
            ProjectMergeFederatedCommand.ELEMENTS_FLAG,
            ProjectMergeFederatedCommand.PHASE_FLAG,
        ]
        if any(flag not in allowed for flag in flags):
            return False
        if ProjectMergeFederatedCommand.ELEMENTS_FLAG in flags:
            # A join of given elements stands alone.
            return not direct and not no_phase and ProjectMergeFederatedCommand.PHASE_FLAG not in flags and ProjectMergeFederatedCommand.GUID_FLAG not in flags and ProjectMergeFederatedCommand.CLASS_FLAG not in flags and all(value.strip() and not value.startswith("--") for value in values)
        if ProjectMergeFederatedCommand.PHASE_FLAG in flags and no_phase:
            return False
        if not direct and not no_phase and ProjectMergeFederatedCommand.GUID_FLAG not in flags and ProjectMergeFederatedCommand.PHASE_FLAG not in flags:
            return False

        return all(value.strip() and not value.startswith("--") for value in values)
