from typing import ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentExamplesCommand


class ContextExamplesCommand(ComponentExamplesCommand):
    """
    Complete examples of ``infobim context``: ``infobim context --examples``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="infobim_context_examples",
        logical_component="context",
        description="Show complete examples, step by step.",
        depends_on=None,
        arguments=[
            {
                "accepts": ["--examples"],
                "description": "Show flows of several steps, ready to be copied.",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "context"

    FLOWS: ClassVar[Dict[str, List[Dict[str, str]]]] = {
        "Find out what an entity has": [
            {
                "description": "List every type of entity",
                "command": "infobim context --entity --inspect",
            },
            {
                "description": "See the fields of one of them",
                "command": "infobim context --entity task --inspect",
            },
            {
                "description": "Describe an IFC class",
                "command": "infobim context --entity IfcWall --describe",
            },
        ],
        "List the elements of a kind": [
            {
                "description": "List the kinds, with the identifier of each one",
                "command": "infobim context --kind --inspect",
            },
            {
                "description": "List the elements of one of them in the project",
                "command": "infobim project --kind KIND_ID --list",
            },
        ],
    }
