from typing import ClassVar, List, Type

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.drawing.plugin.command.view import DrawingViewDiscoveryCommand
from infobim.drawing.plugin.machine.drawing_view_discovery.machine import (
    ConvertedDrawingViewDiscoveryStateTransitionHandler,
    DrawingViewDiscoveryStateTransitionHandler,
)


class ConvertedDrawingViewDiscoveryCommand(DrawingViewDiscoveryCommand):
    """
    Discover the Drawing Views of a DWG sheet whose DXF was already converted.

    The caller converted the DWG and hands the DXF in: the machine this
    command runs has no conversion step, it saves the DXF and goes on with
    the same states as ``DrawingViewDiscoveryCommand``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="drawing_view_discovery_converted",
        logical_component="drawing",
        description=(
            "Discover the Drawing Views of a DWG sheet from the DXF it was "
            "already converted into, and model them in the project."
        ),
        arguments=[
            {
                "accepts": ["--global-id"],
                "valued": True,
                "parameter": "global_id",
                "description": (
                    "Select the project by the GlobalId carried by its "
                    "IfcProject. When omitted, resolve the project from the "
                    "current working directory."
                ),
                "type": "str",
            },
            {
                "accepts": ["--view"],
                "valued": True,
                "parameter": "file_open_path",
                "description": "DWG sheet whose Drawing Views are discovered.",
                "type": "Path",
                "usage": (
                    "infobim drawing [--global-id <project-global-id>] "
                    "--view <sheet.dwg> --dxf <converted.dxf>"
                ),
            },
            {
                "accepts": ["--dxf"],
                "valued": True,
                "parameter": "converted_dxf_path",
                "description": "The DXF the DWG sheet was already converted into.",
                "type": "Path",
            },
        ],
    )

    DXF_FLAG: ClassVar[str] = "--dxf"
    FLAGS: ClassVar[List[str]] = ["--view", "--global-id", "--dxf"]
    REQUIRED_FLAGS: ClassVar[List[str]] = ["--view", "--dxf"]
    HANDLER_TYPE: ClassVar[Type[DrawingViewDiscoveryStateTransitionHandler]] = (
        ConvertedDrawingViewDiscoveryStateTransitionHandler
    )
