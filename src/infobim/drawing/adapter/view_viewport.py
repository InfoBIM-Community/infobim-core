from typing import ClassVar, Dict, List, Optional, Tuple

from ezdxf import units
from ezdxf.layouts import Layout
from ezdxf.document import Drawing
from ezdxf.entities import Viewport

from infobim.drawing.domain.model.view import DrawingBoundary


class DxfViewportRegions:
    """
    Read the model-space regions the paper-space viewports of a sheet show.

    Each viewport shows a rectangle of model space centred on its view
    centre, as tall as its view height and as wide as its own aspect
    ratio makes it. Its scale is the ratio between the model height shown
    and the paper height it is drawn at, both in the same unit: the paper
    is in the unit the page setup of its sheet says, millimetres or inches
    (the measurement system of the file is not it: a metric sheet is often in
    a file that says it is imperial), and the model in the unit the file says
    it is drawn in. A model that does not say its unit has no scale, and
    neither has a sheet whose paper is not measured in a unit of length. The
    overall viewport every paper space layout carries shows the layout itself,
    not a view, and is left out.
    """

    OVERALL_VIEWPORT_ID: ClassVar[int] = 1
    SCALE_DECIMALS: ClassVar[int] = 2
    # The paper units of a page setup, as DXF numbers them: 0 is inches, 1 millimetres and 2 pixels, which are not a length.
    PAPER_UNITS: ClassVar[Dict[int, int]] = {0: units.IN, 1: units.MM}

    @classmethod
    def of(cls, document: Drawing) -> List[Tuple[DrawingBoundary, Optional[str]]]:
        regions: List[Tuple[DrawingBoundary, Optional[str]]] = []
        layout: Layout
        for layout in document.layouts:
            if layout.is_modelspace:
                continue
            model_to_paper: Optional[float] = cls._model_to_paper(document, layout)
            viewport: Viewport
            for viewport in layout.query("VIEWPORT"):
                region: Optional[Tuple[DrawingBoundary, Optional[str]]] = cls._region(
                    viewport, model_to_paper
                )
                if region is not None:
                    regions.append(region)
        return regions

    @classmethod
    def scale_of(cls, document: Drawing, sheet: str, paper_per_model: float) -> Optional[str]:
        """
        The scale, as ``1:100``, of a viewport of the sheet that draws a unit of the model on ``paper_per_model`` units of paper.

        It is None when there is none to say: the model does not say its unit, or the paper of the sheet is not measured in a unit of length.

        Raises:
            KeyError: the drawing has no layout ``sheet``.
            ValueError: the layout is the model space, which is not drawn on paper.
        """
        layout: Layout = document.layouts.get(sheet)
        if layout.is_modelspace:
            raise ValueError(f"The layout {sheet!r} is the model space, which is not drawn on paper, so it has no scale.")
        model_to_paper: Optional[float] = cls._model_to_paper(document, layout)
        return None if model_to_paper is None else cls._scale(model_to_paper / paper_per_model)

    @classmethod
    def _model_to_paper(cls, document: Drawing, layout: Layout) -> Optional[float]:
        paper_unit: Optional[int] = cls.PAPER_UNITS.get(layout.dxf.plot_paper_units)
        if paper_unit is None or document.units == units.InsertUnits.Unitless:
            return None
        return float(units.conversion_factor(document.units, paper_unit))

    @classmethod
    def _region(cls, viewport: Viewport, model_to_paper: Optional[float]) -> Optional[Tuple[DrawingBoundary, Optional[str]]]:
        if viewport.dxf.id == cls.OVERALL_VIEWPORT_ID:
            return None
        paper_width: float = float(viewport.dxf.width)
        paper_height: float = float(viewport.dxf.height)
        view_height: float = float(viewport.dxf.view_height)
        if paper_width <= 0.0 or paper_height <= 0.0 or view_height <= 0.0:
            return None

        view_width: float = view_height * paper_width / paper_height
        center_x: float = float(viewport.dxf.view_center_point.x)
        center_y: float = float(viewport.dxf.view_center_point.y)
        boundary: DrawingBoundary = DrawingBoundary(
            center_x - view_width / 2.0,
            center_y - view_height / 2.0,
            center_x + view_width / 2.0,
            center_y + view_height / 2.0,
        )
        return boundary, None if model_to_paper is None else cls._scale(view_height * model_to_paper / paper_height)

    @classmethod
    def _scale(cls, ratio: float) -> str:
        rounded: float = round(ratio, cls.SCALE_DECIMALS)
        if rounded == int(rounded):
            return f"1:{int(rounded)}"
        return f"1:{rounded}"
