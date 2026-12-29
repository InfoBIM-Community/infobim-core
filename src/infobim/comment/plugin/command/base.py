from typing import ClassVar

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentHelpCommand


class CommentBaseCommand(ComponentHelpCommand):
    """
    Entry-point command shown when running ``infobim comment``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="infobim_comment_base",
        logical_component="comment",
        description="Base comment component command handler.",
        depends_on=None,
        arguments=[
            {
                "accepts": [
                    "--help",
                    "-h",
                ],
                "description": (
                    "Print the essential examples and the tree of commands "
                    "registered under the ``comment`` component of InfoBIM."
                ),
            },
        ],
        examples=[
            {
                "description": "Comment on an entity of the project of the current folder",
                "command": 'infobim comment --guid ENTITY_ID --create "Check this"',
            },
            {
                "description": "List the comments of an entity",
                "command": "infobim comment --guid ENTITY_ID --list",
            },
            {
                "description": "Delete a comment",
                "command": "infobim comment --delete COMMENT_ID",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "comment"
    TITLE: ClassVar[str] = "Comment Commands"
    DESCRIPTION: ClassVar[str] = "Available comment utilities."
