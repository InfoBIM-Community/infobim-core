from pathlib import Path
from typing import Any, ClassVar, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.project.adapter.contract import ProjectGuard
from infobim.project.plugin.machine.ifc_element_federate.machine import (
    IfcElementFederateStateTransitionHandler,
)


class ProjectFederateCommand(CliCommandPort):
    """
    Federate one IFC element of an InfoBIM project.

    The element is named by the IFC model that holds it, ``--ifc-model-path``,
    and by its GlobalId, ``--guid``; both are required, because an element is
    only known by the model it is in. The project is the one ``--global-id``
    selects, or the one the current directory is in. The command checks the
    project and runs the machine that federates the element, which owns
    everything from there.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_federate",
        logical_component="project",
        description="Federate an IFC element of an InfoBIM Project.",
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
                "accepts": ["--ifc-model-path"],
                "valued": True,
                "parameter": "ifc_model_path",
                "description": "The IFC model that holds the element to federate, by its path or relative to the project.",
                "type": "Path",
            },
            {
                "accepts": ["--guid"],
                "valued": True,
                "parameter": "ifc_element_guid",
                "description": "The GlobalId of the IFC element to federate.",
                "type": "str",
            },
            {
                "accepts": ["--federate"],
                "description": "Federate the IFC element of the project.",
                "usage": "infobim project --federate --ifc-model-path <model.ifc> --guid <element-global-id> [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    FEDERATE_FLAG: ClassVar[str] = "--federate"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    GUID_FLAG: ClassVar[str] = "--guid"
    MODEL_PATH_FLAG: ClassVar[str] = "--ifc-model-path"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """
        Match the federation of an element at the CLI routing stage.
        """
        if not args or args[0] != ProjectFederateCommand.COMPONENT:
            return False

        return ProjectFederateCommand._matches(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        """
        Check that the arguments are a federation and that the project they select is an InfoBIM project.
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
        Run the machine that federates the element.
        """
        return IfcElementFederateStateTransitionHandler(context=self._request.context).execute()

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """
        Report whether these scoped args are --federate, with --ifc-model-path and --guid, each with a value, and
        optionally --global-id with a value, in any order and none repeated.
        """
        remaining: List[str] = list(scoped_args)
        if remaining.count(ProjectFederateCommand.FEDERATE_FLAG) != 1:
            return False
        remaining.remove(ProjectFederateCommand.FEDERATE_FLAG)

        if len(remaining) % 2 != 0:
            return False
        flags: List[str] = remaining[0::2]
        values: List[str] = remaining[1::2]
        if len(set(flags)) != len(flags):
            return False
        required: List[str] = [ProjectFederateCommand.MODEL_PATH_FLAG, ProjectFederateCommand.GUID_FLAG]
        if any(flag not in flags for flag in required):
            return False
        allowed: List[str] = [*required, ProjectFederateCommand.SELECTOR_FLAG]
        if any(flag not in allowed for flag in flags):
            return False

        return all(value.strip() and not value.startswith("--") for value in values)
