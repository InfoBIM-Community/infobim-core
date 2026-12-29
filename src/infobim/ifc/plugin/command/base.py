from typing import ClassVar

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentHelpCommand


class IfcBaseCommand(ComponentHelpCommand):
    """
    Entry-point command shown when running ``infobim ifc``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="ifc_base",
        logical_component="ifc",
        description="Base IFC component command handler.",
        depends_on=None,
        arguments=[
            {
                "accepts": [
                    "--help",
                    "-h",
                ],
                "description": (
                    "Print the essential examples and the tree of commands "
                    "registered under the ``ifc`` component of InfoBIM."
                ),
            },
        ],
        examples=[
            {
                "description": "Check every IFC model of the project of the current folder",
                "command": "infobim ifc --health",
            },
            {
                "description": "Inspect an element by its GlobalId",
                "command": "infobim ifc --guid ELEMENT_GUID --inspect",
            },
            {
                "description": "List the property sets of an element",
                "command": "infobim ifc --guid ELEMENT_GUID --pset",
            },
            {
                "description": "Describe an IFC class",
                "command": "infobim ifc --ifc-class IfcWall --describe",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "ifc"
    TITLE: ClassVar[str] = "IFC Commands"
    DESCRIPTION: ClassVar[str] = "Available IFC file utilities."
