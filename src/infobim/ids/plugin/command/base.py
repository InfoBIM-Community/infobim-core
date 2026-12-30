from typing import ClassVar

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentHelpCommand


class IdsBaseCommand(ComponentHelpCommand):
    """Entry-point command shown when running ``infobim ids``."""

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="ids_base",
        logical_component="ids",
        description="Base IDS component command handler.",
        depends_on=None,
        arguments=[
            {
                "accepts": ["--help", "-h"],
                "description": "Print the essential examples and the tree of commands registered under the ids component of InfoBIM.",
            },
        ],
        examples=[
            {
                "description": "Validate an IDS file",
                "command": "infobim ids --validate walls-need-phase.ids",
            },
            {
                "description": "List the IDS files of the project",
                "command": "infobim ids --list",
            },
            {
                "description": "Evaluate an IDS file against one IFC model",
                "command": "infobim ids --evaluate walls-need-phase.ids --ifc-model-path model.ifc",
            },
            {
                "description": "Evaluate an IDS file against the federation",
                "command": "infobim ids --evaluate walls-need-phase.ids --federated",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "ids"
    TITLE: ClassVar[str] = "IDS Commands"
    DESCRIPTION: ClassVar[str] = "Information Delivery Specification utilities."
