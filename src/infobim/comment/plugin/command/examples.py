from typing import ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentExamplesCommand


class CommentExamplesCommand(ComponentExamplesCommand):
    """
    Complete examples of ``infobim comment``: ``infobim comment --examples``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="infobim_comment_examples",
        logical_component="comment",
        description="Show complete examples, step by step.",
        depends_on=None,
        arguments=[
            {
                "accepts": ["--examples"],
                "description": "Show flows of several steps, ready to be copied.",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "comment"

    FLOWS: ClassVar[Dict[str, List[Dict[str, str]]]] = {
        "Talk about an entity": [
            {
                "description": "Work from the folder of the project",
                "command": "cd my-project",
            },
            {
                "description": "Comment on it",
                "command": 'infobim comment --guid ENTITY_ID --create "Check this" --author Ana',
            },
            {
                "description": "List the comments, with their ids",
                "command": "infobim comment --guid ENTITY_ID --list",
            },
            {
                "description": "Change a comment",
                "command": 'infobim comment --update COMMENT_ID --text "Checked"',
            },
            {
                "description": "Delete it",
                "command": "infobim comment --delete COMMENT_ID",
            },
        ],
    }
