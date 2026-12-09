from pathlib import Path
from typing import Any, ClassVar, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.drawing.plugin.command.views_federate import DrawingViewsFederateCommand


class ConvertedDrawingViewsFederateCommand(DrawingViewsFederateCommand):
    """
    Federate one layout of a DWG drawing whose DXF was already converted.

    The caller converted the DWG and hands the DXF in: it is read only for the
    units the drawing is in and for the layouts it has, and nothing of it is
    kept.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="drawing_views_federate_converted",
        logical_component="drawing",
        description=(
            "Place one layout of a DWG drawing, with what it frames of the "
            "model, in a storey of the federation of the project, from the "
            "DXF it was already converted into."
        ),
        arguments=[
            *DrawingViewsFederateCommand.METADATA.arguments,
            {
                "accepts": ["--dxf"],
                "valued": True,
                "parameter": "converted_dxf_path",
                "description": "The DXF the DWG drawing was already converted into.",
                "type": "Path",
            },
        ],
    )

    FLAGS: ClassVar[List[str]] = ["--view", "--global-id", "--federate-view", "--storey", "--layout", "--regions", "--dxf"]
    REQUIRED_FLAGS: ClassVar[List[str]] = ["--view", "--federate-view", "--storey", "--layout", "--regions", "--dxf"]

    def _units_source(self, context: Any, drawing: Path) -> Path:
        received: Path = Path(RequiredParameter.of(context, "converted_dxf_path")).expanduser().resolve()
        if drawing.suffix.lower() != ".dwg":
            raise ValueError(f"A converted DXF is received for a DWG drawing, not for {drawing}.")
        if received.suffix.lower() != ".dxf" or not received.is_file():
            raise ValueError(f"The converted DXF is not a DXF file: {received}")
        return received
