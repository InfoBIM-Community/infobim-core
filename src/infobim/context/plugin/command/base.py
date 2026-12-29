from typing import ClassVar

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentHelpCommand


class ContextBaseCommand(ComponentHelpCommand):
    """
    Entry-point command shown when running ``infobim context``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="infobim_context_base",
        logical_component="context",
        description="Base context component command handler.",
        depends_on=None,
        arguments=[
            {
                "accepts": [
                    "--help",
                    "-h",
                ],
                "description": (
                    "Print the essential examples and the tree of commands "
                    "registered under the ``context`` component of InfoBIM."
                ),
            },
        ],
        examples=[
            {
                "description": "List every type of entity",
                "command": "infobim context --entity --inspect",
            },
            {
                "description": "Describe a term or an IFC class",
                "command": "infobim context --entity IfcWall --describe",
            },
            {
                "description": "List the kinds of elements of the AECO taxonomy",
                "command": "infobim context --kind --inspect",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "context"
    TITLE: ClassVar[str] = "Context Commands"
    DESCRIPTION: ClassVar[str] = "Available utilities for the terms the ontologies define."
