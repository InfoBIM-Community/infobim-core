from typing import ClassVar, List
from urllib.parse import quote

from rdflib import URIRef

from infobim.drawing.domain.model.view import DrawingView


class DrawingViewIris:
    """
    Deterministic IRIs of a sheet, its views and the links between them.

    Every IRI hangs from the project, named by its IfcProject GlobalId, and
    from the sheet, named by the SHA-256 of its bytes, so the same sheet in
    the same project always gets the same IRIs. A view is named by its
    title, percent-encoded, which has to be unique among the views of the
    sheet without regard to case: two views of one title would share the
    IRIs.
    """

    SCHEME: ClassVar[str] = "urn:infobim:project/"

    def __init__(self, project_global_id: str, sheet_identifier: str, views: List[DrawingView]) -> None:
        self._project: str = quote(project_global_id, safe="")
        self._sheet: str = sheet_identifier
        titles: List[str] = [view.title.lower() for view in views]
        repeated: List[str] = sorted({title for title in titles if titles.count(title) > 1})
        if repeated:
            raise ValueError(f"The views of a sheet must have titles that differ, and these are repeated: {', '.join(repeated)}.")
        self._views: List[DrawingView] = list(views)

    def sheet_document(self) -> URIRef:
        return self._iri("document")

    def view_document(self, view: DrawingView) -> URIRef:
        return self._iri("document", self._key(view))

    def sheet_link_element(self) -> URIRef:
        return self._iri("link", "sheet")

    def view_link_element(self, view: DrawingView) -> URIRef:
        return self._iri("link", "view", self._key(view))

    def sheet_to_view_link(self, view: DrawingView) -> URIRef:
        return self._iri("link", "sheet-to-view", self._key(view))

    def presentation_area(self) -> URIRef:
        return self._iri("step")

    def presentation_view(self, view: DrawingView) -> URIRef:
        return self._iri("step", "view", self._key(view))

    def presentation_view_geometry(self, view: DrawingView) -> URIRef:
        return self._iri("step", "view", self._key(view), "geometry")

    def representation_relationship(self, view: DrawingView) -> URIRef:
        return self._iri("step", "relationship", self._key(view))

    def _iri(self, family: str, *segments: str) -> URIRef:
        tail: str = "".join(f"/{segment}" for segment in segments)
        return URIRef(f"{self.SCHEME}{self._project}/{family}/{self._sheet}{tail}")

    def _key(self, view: DrawingView) -> str:
        if view not in self._views:
            raise ValueError(f"The view {view.title!r} is not one of the views these IRIs were made for.")
        return quote(view.title, safe="")
