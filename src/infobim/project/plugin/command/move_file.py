from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from ontobdc.cli.adapter.logger import NullLogRepository
from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.model.logger import LogStrategyConfig
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.port.logger import LoggerAwarePort, LogRepositoryPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.container.plugin.machine.file_move.machine import FileMoveStateTransitionHandler

from infobim.project.adapter.contract import ProjectGuard
from infobim.project.plugin.machine.project_file_move.state import ProjectFileMoveProcessState
from infobim.project.plugin.machine.project_file_move.statechart import ProjectFileMoveStatechart


class ProjectMoveFileCommand(CliCommandPort, LoggerAwarePort):
    """
    Move a file or folder of a project into another folder of it.

    It is the move of a container, which runs the file move machine of the project: after the container's own steps, what
    the federation says of the files by their path follows the file: the IFC file each federated element was copied from,
    the drawing of each federated layout and the registry of the federated workbooks. Nothing is moved out of a dataset,
    into one, or with one.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_move_file",
        logical_component="project",
        description="Move a file or folder of an InfoBIM Project into another folder of it.",
        arguments=[
            {
                "accepts": ["--global-id"],
                "valued": True,
                "description": (
                    "Select the project by the GlobalId carried by its IfcProject or by the container storage identifier. "
                    "When omitted, resolve the project from the current working directory."
                ),
                "type": "str",
            },
            {
                "accepts": ["--move"],
                "valued": True,
                "parameter": "file_move_source",
                "description": "Path, relative to the project, of the file or folder to move.",
                "type": "str",
                "usage": "infobim project --move <path> --to <folder> [--global-id <project-global-id>]",
            },
            {
                "accepts": ["--to"],
                "valued": True,
                "parameter": "file_move_target",
                "description": "Path, relative to the project, of the folder it is moved into; `.` is the project itself.",
                "type": "str",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    MOVE_FLAG: ClassVar[str] = "--move"
    TO_FLAG: ClassVar[str] = "--to"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    SOURCE_KEY: ClassVar[str] = "file_move_source"
    TARGET_KEY: ClassVar[str] = "file_move_target"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"
    CAPABILITY_ROOT_PACKAGES: ClassVar[Tuple[str, ...]] = ("ontobdc", "infobim")

    @classmethod
    def accepts(cls, args: List[str]) -> bool:
        if not args or args[0] != cls.COMPONENT:
            return False

        return cls.values(args[1:]) is not None

    @classmethod
    def values(cls, scoped_args: List[str]) -> Optional[Dict[str, str]]:
        """
        The value of each flag when these scoped args are --move and --to with a value each and optionally --global-id
        with one, in any order; none when they are anything else.
        """
        found: Dict[str, str] = {}
        remaining: List[str] = list(scoped_args)
        while remaining:
            flag: str = remaining[0]
            if (
                flag not in (cls.MOVE_FLAG, cls.TO_FLAG, cls.SELECTOR_FLAG)
                or flag in found
                or len(remaining) < 2
                or not remaining[1].strip()
                or remaining[1].startswith("--")
            ):
                return None
            found[flag] = remaining[1]
            del remaining[:2]

        return found if cls.MOVE_FLAG in found and cls.TO_FLAG in found else None

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request
        self._logger: LogRepositoryPort = NullLogRepository()
        self._log_strategy: Any = None

    @property
    def log_strategy(self) -> Any:
        return self._log_strategy

    def set_log_strategy(self, log_strategy: LogStrategyConfig) -> None:
        self._log_strategy = log_strategy
        self._logger = log_strategy.log_repository

    def check(self) -> bool:
        values: Optional[Dict[str, str]] = self.values(self._request.command_args)
        if values is None:
            return False

        project_path: Any = self._request.context.get_parameter_value(self.PROJECT_PATH_KEY)
        if not isinstance(project_path, str) or not project_path.strip():
            return False

        ProjectGuard.guard(Path(project_path).expanduser().resolve(), self._request.context.root_path)
        self._request.context.set_parameter_value(self.SOURCE_KEY, values[self.MOVE_FLAG])
        self._request.context.set_parameter_value(self.TARGET_KEY, values[self.TO_FLAG])

        return True

    def run(self) -> CommandResponse:
        """
        Drive the file move machine of the project and report where the file went.
        """
        return FileMoveStateTransitionHandler(
            context=self._request.context,
            logger=self._logger,
            statechart=ProjectFileMoveStatechart,
            states=ProjectFileMoveProcessState,
            root_packages=list(self.CAPABILITY_ROOT_PACKAGES),
        ).execute()
