from typing import ClassVar

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentHelpCommand


class IcsBaseCommand(ComponentHelpCommand):
    """Entry-point command shown when running ``infobim ics``."""

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="ics_base",
        logical_component="ics",
        description="Base ICS component command handler.",
        depends_on=None,
        arguments=[
            {
                "accepts": ["--help", "-h"],
                "description": "Print the essential examples and the tree of commands registered under the ics component of InfoBIM.",
            },
        ],
        examples=[
            {
                "description": "Validate an ICS file",
                "command": "infobim ics --validate cores-por-fase.icsx",
            },
            {
                "description": "List the ICS files of the project",
                "command": "infobim ics --list",
            },
            {
                "description": "Evaluate an ICS file against one IFC model",
                "command": "infobim ics --evaluate cores-por-fase.icsx --ifc-model-path model.ifc",
            },
            {
                "description": "Evaluate an ICS file against the federation",
                "command": "infobim ics --evaluate cores-por-fase.icsx --federated",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "ics"
    TITLE: ClassVar[str] = "ICS Commands"
    DESCRIPTION: ClassVar[str] = "Information Color Specification utilities."
