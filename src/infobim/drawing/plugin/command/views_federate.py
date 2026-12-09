from pathlib import Path
from typing import Any, ClassVar, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.drawing.adapter.federated_view import FederatedDrawingViews, Region
from infobim.drawing.adapter.taxonomy import DrawingViewContextKeys
from infobim.drawing.plugin.command.view import DrawingViewDiscoveryCommand


class DrawingViewsFederateCommand(DrawingViewDiscoveryCommand):
    """
    Federate one layout of a drawing.

    An IFC file that places what the layout frames of the model in a storey is
    put next to the IFC files of the project's federation; the drawing is not
    copied, the file refers to it, and to only that layout of it. A sheet
    says its scale, the one most of its paper is drawn at, in the
    ``EPset_Drawing`` of the file. A DWG drawing must have been converted
    already: its DXF is handed in.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="drawing_views_federate",
        logical_component="drawing",
        description=(
            "Place one layout of a drawing, with what it frames of the model, "
            "in a storey of the federation of the project."
        ),
        arguments=[
            *DrawingViewDiscoveryCommand.METADATA.arguments,
            {
                "accepts": ["--storey"],
                "valued": True,
                "parameter": "federate_storey",
                "description": "The GlobalId of the storey of the federation the layout belongs to.",
                "type": "str",
            },
            {
                "accepts": ["--federate-view"],
                "valued": True,
                "parameter": "federate_view",
                "description": "The title the federated layout takes.",
                "type": "str",
            },
            {
                "accepts": ["--layout"],
                "valued": True,
                "parameter": "federate_layout",
                "description": "The layout of the drawing to federate: Model, or the name of a sheet.",
                "type": "str",
            },
            {
                "accepts": ["--regions"],
                "valued": True,
                "parameter": "federate_regions",
                "description": (
                    "What the layout frames of the model, in the units of the "
                    "drawing: a JSON array of objects with minX, minY, maxX and "
                    "maxY, one for each region, and for each viewport of a "
                    "sheet its paperPerModel too: the units of paper one unit "
                    "of the drawing takes in it."
                ),
                "type": "str",
            },
        ],
    )

    FLAGS: ClassVar[List[str]] = ["--view", "--global-id", "--federate-view", "--storey", "--layout", "--regions"]
    REQUIRED_FLAGS: ClassVar[List[str]] = ["--view", "--federate-view", "--storey", "--layout", "--regions"]

    def run(self) -> CommandResponse:
        context: Any = self._request.context
        drawing: Path = Path(
            RequiredParameter.of(context, DrawingViewContextKeys.DRAWING_PATH)
        ).expanduser().resolve()
        container: Path = Path(
            RequiredParameter.of(context, DrawingViewContextKeys.CONTAINER_PATH)
        ).expanduser().resolve()
        title: str = RequiredParameter.of(context, "federate_view")
        storey: str = RequiredParameter.of(context, "federate_storey")
        layout: str = RequiredParameter.of(context, "federate_layout")
        regions: List[Region] = FederatedDrawingViews.regions_of(RequiredParameter.of(context, "federate_regions"))
        ifc: Path = FederatedDrawingViews.federate(container, drawing, self._units_source(context, drawing), title, storey, layout, regions)
        return CommandResponse(
            title="Federated Drawing Layout",
            description=f"Federated the layout {layout} of {drawing.name}, as {title}.",
            content={"ifc": str(ifc)},
        )

    def _units_source(self, context: Any, drawing: Path) -> Path:
        """The DXF the drawing units are read from: the drawing itself."""
        if drawing.suffix.lower() != ".dxf":
            raise ValueError(f"The drawing {drawing.name} is not a DXF: a DWG is federated from the DXF it was converted into.")
        return drawing
