import math
import re
from pathlib import Path
from typing import Any, ClassVar, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.drawing.adapter.federated_view import FederatedDrawingViews
from infobim.drawing.adapter.paper_scale import FederatedPaperScale
from infobim.drawing.adapter.taxonomy import DrawingViewContextKeys
from infobim.drawing.plugin.command.view import DrawingViewDiscoveryCommand


class DrawingViewsFederatePaperCommand(DrawingViewDiscoveryCommand):
    """
    Federate a page of a PDF, or an image, as a drawing.

    The page is put in a storey of the federation as a layout of a DXF is: an IFC file with an annotation that refers to the file
    by its path, and to only that page by the identification of the reference, put next to the IFC files of the federation. What it
    frames is the paper, whose size the caller reads from the file (a PDF page in points, an image in pixels and its resolution) and gives
    in millimetres, drawn at the scale, so the annotation takes the scale times that of the building. The file is not copied or changed.
    """

    SCALE_PATTERN: ClassVar["re.Pattern[str]"] = re.compile(r"1:([1-9][0-9]*)")

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="drawing_views_federate_paper",
        logical_component="drawing",
        description="Place a page of a PDF, or an image, as a drawing in a storey of the federation of the project.",
        arguments=[
            *DrawingViewDiscoveryCommand.METADATA.arguments,
            {
                "accepts": ["--federate-paper"],
                "valued": True,
                "parameter": "federate_paper",
                "description": "The title the federated drawing takes.",
                "type": "str",
            },
            {
                "accepts": ["--storey"],
                "valued": True,
                "parameter": "paper_storey",
                "description": "The GlobalId of the storey of the federation the drawing belongs to.",
                "type": "str",
            },
            {
                "accepts": ["--page"],
                "valued": True,
                "parameter": "paper_page",
                "description": "The page of the PDF that is the drawing, from 1; 1 for an image.",
                "type": "str",
            },
            {
                "accepts": ["--scale"],
                "valued": True,
                "parameter": "paper_scale",
                "description": "The scale the page was drawn at, 1:<number>, as 1:100.",
                "type": "str",
            },
            {
                "accepts": ["--paper-width"],
                "valued": True,
                "parameter": "paper_width",
                "description": "The width of the paper, in millimetres.",
                "type": "str",
            },
            {
                "accepts": ["--paper-height"],
                "valued": True,
                "parameter": "paper_height",
                "description": "The height of the paper, in millimetres.",
                "type": "str",
            },
        ],
    )

    FLAGS: ClassVar[List[str]] = [
        "--view", "--global-id", "--federate-paper", "--storey", "--page", "--scale", "--paper-width", "--paper-height",
    ]
    REQUIRED_FLAGS: ClassVar[List[str]] = [
        "--view", "--federate-paper", "--storey", "--page", "--scale", "--paper-width", "--paper-height",
    ]

    def run(self) -> CommandResponse:
        """
        Federate the page.

        Raises:
            ValueError: the file is not a PDF or an image of the project, the page is not a number from 1, the scale is not
                ``1:<number>``, the size of the paper is not a number above zero, or the federation refuses the drawing.
        """
        context: Any = self._request.context
        drawing: Path = Path(RequiredParameter.of(context, DrawingViewContextKeys.DRAWING_PATH)).expanduser().resolve()
        container: Path = Path(RequiredParameter.of(context, DrawingViewContextKeys.CONTAINER_PATH)).expanduser().resolve()
        title: str = RequiredParameter.of(context, "federate_paper")
        storey: str = RequiredParameter.of(context, "paper_storey")
        page: str = str(RequiredParameter.of(context, "paper_page"))
        scale: str = str(RequiredParameter.of(context, "paper_scale"))

        if drawing.suffix.lower() != FederatedPaperScale.PDF_SUFFIX and drawing.suffix.lower() not in FederatedPaperScale.IMAGE_SUFFIXES:
            raise ValueError(f"The file {drawing.name} is not a PDF or an image ({', '.join([FederatedPaperScale.PDF_SUFFIX, *FederatedPaperScale.IMAGE_SUFFIXES])}).")
        if not page.isdigit() or int(page) < 1:
            raise ValueError(f"The page {page} is not a page number: they start at 1.")
        if drawing.suffix.lower() != FederatedPaperScale.PDF_SUFFIX and int(page) != 1:
            raise ValueError(f"The image {drawing.name} has one page, and the page {page} was asked.")
        found = self.SCALE_PATTERN.fullmatch(scale)
        if found is None:
            raise ValueError(f"The scale {scale} is not of the form 1:<number>, as 1:100.")
        width: float = self._millimetres(RequiredParameter.of(context, "paper_width"), "width")
        height: float = self._millimetres(RequiredParameter.of(context, "paper_height"), "height")

        ifc: Path = FederatedDrawingViews.federate_paper(container, drawing, page, title, storey, int(found.group(1)), width, height)
        return CommandResponse(
            title="Federated Drawing",
            description=f"Federated the page {page} of {drawing.name}, as {title}, at {scale}.",
            content={"ifc": str(ifc)},
        )

    @staticmethod
    def _millimetres(text: Any, what: str) -> float:
        try:
            value: float = float(text)
        except ValueError as error:
            raise ValueError(f"The {what} of the paper, {text}, is not a number of millimetres.") from error
        if not (math.isfinite(value) and value > 0):
            raise ValueError(f"The {what} of the paper has to be above zero: {text}.")
        return value
