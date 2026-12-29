from typing import ClassVar

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentHelpCommand


class AnnotationBaseCommand(ComponentHelpCommand):
    """
    Entry-point command shown when running ``infobim annotate``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="annotate_base",
        logical_component="annotate",
        description="Base annotation component command handler.",
        depends_on=None,
        arguments=[
            {
                "accepts": [
                    "--help",
                    "-h",
                ],
                "description": (
                    "Print the essential examples and the tree of commands "
                    "registered under the ``annotate`` component of InfoBIM."
                ),
            },
        ],
        examples=[
            {
                "description": "Create an annotation in the project of the current folder",
                "command": 'infobim annotate --type issue --title "Crack in the wall"',
            },
            {
                "description": "List the annotations, with the id of each one",
                "command": "infobim annotate --list",
            },
            {
                "description": "Change an annotation by its id",
                "command": 'infobim annotate --guid ANNOTATION_ID --text "Seen on site"',
            },
            {
                "description": "Export the annotations of a type to Excel",
                "command": "infobim annotate --export excel --type issue",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "annotate"
    TITLE: ClassVar[str] = "Annotation Commands"
    DESCRIPTION: ClassVar[str] = "Available annotation utilities."
