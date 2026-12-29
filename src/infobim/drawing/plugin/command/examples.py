from typing import ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentExamplesCommand


class DrawingExamplesCommand(ComponentExamplesCommand):
    """
    Complete examples of ``infobim drawing``: ``infobim drawing --examples``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="drawing_examples",
        logical_component="drawing",
        description="Show complete examples, step by step.",
        depends_on=None,
        arguments=[
            {
                "accepts": ["--examples"],
                "description": "Show flows of several steps, ready to be copied.",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "drawing"

    FLOWS: ClassVar[Dict[str, List[Dict[str, str]]]] = {
        "Find the views of a drawing": [
            {
                "description": "Copy the drawing into the folder of the project",
                "command": "cp /path/to/sheet.dxf my-project/",
            },
            {
                "description": "Work from the folder of the project",
                "command": "cd my-project",
            },
            {
                "description": "Bring the project up to date with its files",
                "command": "infobim project --refresh",
            },
            {
                "description": "Find the views of the sheet",
                "command": "infobim drawing --view sheet.dxf",
            },
        ],
    }
