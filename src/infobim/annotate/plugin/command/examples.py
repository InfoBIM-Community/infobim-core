from typing import ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentExamplesCommand


class AnnotationExamplesCommand(ComponentExamplesCommand):
    """
    Complete examples of ``infobim annotate``: ``infobim annotate --examples``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="annotate_examples",
        logical_component="annotate",
        description="Show complete examples, step by step.",
        depends_on=None,
        arguments=[
            {
                "accepts": ["--examples"],
                "description": "Show flows of several steps, ready to be copied.",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "annotate"

    FLOWS: ClassVar[Dict[str, List[Dict[str, str]]]] = {
        "Write down an issue and close it": [
            {
                "description": "Work from the folder of the project",
                "command": "cd my-project",
            },
            {
                "description": "Create the annotation",
                "command": 'infobim annotate --type issue --title "Crack in the wall"',
            },
            {
                "description": "List the open issues, with their ids",
                "command": "infobim annotate --list --type issue --open",
            },
            {
                "description": "Close the issue",
                "command": "infobim annotate --guid ANNOTATION_ID --completed-at 2026-01-31T18:00:00",
            },
        ],
        "Send the issues to Excel": [
            {
                "description": "Export them in Portuguese",
                "command": "infobim annotate --export excel --type issue --language pt-br",
            },
            {
                "description": "The same, choosing the file",
                "command": "infobim annotate --export excel --type issue --output issues.xlsx",
            },
        ],
    }
