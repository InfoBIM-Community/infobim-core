from pathlib import Path
from typing import Any, ClassVar, Dict, List

from ontobdc.cli.domain.exception.command import CliCommandArgumentException
from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.container.adapter.container_scan import ContainerScan
from ontobdc.container.plugin.command.scan import ContainerScanCommand

from infobim.project.domain.model.contract import ProjectContract


class ProjectScanCommand(CliCommandPort):
    """
    Scan a tree of folders for InfoBIM projects: ``infobim project --scan [--root <folder>]``.

    It is the scan of containers of OntoBDC, narrowed to the containers that carry the reserved InfoBIM dataset, which
    is what makes a container a project. Each project is answered with its name, its description and its path
    relative to the root of the scan; a folder that cannot be read is answered apart, with why.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_scan",
        logical_component="project",
        description="Scan a tree of folders for InfoBIM projects and answer their name, description and relative path.",
        arguments=[
            {
                "accepts": ["--scan"],
                "description": "Scan the tree of folders for InfoBIM projects.",
                "usage": "infobim project --scan [--root <folder>]",
            },
            {
                "accepts": ["--root"],
                "valued": True,
                "optional": True,
                "parameter": "scan_root",
                "description": "The folder the scan starts from. When omitted, the current working directory.",
                "type": "str",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the scan at the CLI routing stage."""
        if not args or args[0] != ProjectScanCommand.COMPONENT:
            return False

        return ContainerScanCommand.root_of(args[1:]) is not False

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        return ContainerScanCommand.root_of(self._request.command_args) is not False

    def run(self) -> CommandResponse:
        """
        Scan from the root, or from the current directory when none is given, and keep the projects.

        Raises:
            CliCommandArgumentException: the root is not a folder.
        """
        stated: Any = ContainerScanCommand.root_of(self._request.command_args)
        root: Path = Path(stated).expanduser().resolve() if isinstance(stated, str) else Path.cwd().resolve()
        try:
            containers, failed = ContainerScan.scan(root)
        except NotADirectoryError as error:
            raise CliCommandArgumentException(str(error)) from error

        projects: List[Dict[str, str]] = [
            container for container in containers if (root / container["path"] / ProjectContract.DATASET_NAME).is_dir()
        ]

        return ContainerScanCommand.respond(root, projects, failed, "project")
