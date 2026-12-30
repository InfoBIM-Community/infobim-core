from typing import ClassVar

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentHelpCommand


class DrawingBaseCommand(ComponentHelpCommand):
    """
    Entry-point command shown when running ``infobim drawing``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="drawing_base",
        logical_component="drawing",
        description="Base drawing component command handler.",
        depends_on=None,
        arguments=[
            {
                "accepts": [
                    "--help",
                    "-h",
                ],
                "description": (
                    "Print the essential examples and the tree of commands "
                    "registered under the ``drawing`` component of InfoBIM."
                ),
            },
        ],
        examples=[
            {
                "description": "Find the views of a sheet of the project of the current folder",
                "command": "infobim drawing --view sheet.dxf",
            },
            {
                "description": "The same, for a DWG that was already converted",
                "command": "infobim drawing --view sheet.dwg --dxf sheet.dxf",
            },
            {
                "description": "Register an A3 sheet template",
                "command": "infobim drawing --sheet-template --register template.dxf --name \"A3 title block\" --paper-size A3",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "drawing"
    TITLE: ClassVar[str] = "Drawing Commands"
    DESCRIPTION: ClassVar[str] = "Available drawing-domain utilities."
