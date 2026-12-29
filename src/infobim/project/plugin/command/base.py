from typing import ClassVar

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentHelpCommand


class ProjectComponentBaseCommand(ComponentHelpCommand):
    """
    Entry-point command shown when running ``infobim project``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_component_base",
        logical_component="project",
        description="Base project component command handler.",
        depends_on=None,
        arguments=[
            {
                "accepts": [
                    "--help",
                    "-h",
                ],
                "description": (
                    "Print the essential examples and the tree of commands "
                    "registered under the ``project`` component of InfoBIM."
                ),
            },
        ],
        examples=[
            {
                "description": "Create a project in the current folder",
                "command": 'infobim project --create "My project"',
            },
            {
                "description": "List the projects, with the id of each one",
                "command": "infobim project --list",
            },
            {
                "description": "Inspect a project by its id",
                "command": "infobim project --global-id PROJECT_ID --inspect",
            },
            {
                "description": "Find the projects under a folder",
                "command": "infobim project --scan --root /path/to/folder",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    TITLE: ClassVar[str] = "Project Commands"
    DESCRIPTION: ClassVar[str] = "Available InfoBIM project-domain utilities."
