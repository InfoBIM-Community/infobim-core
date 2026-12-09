from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, RDF, SKOS, XSD

from infobim.drawing.adapter.taxonomy import DrawingViewNamespaces
from infobim.drawing.domain.model.view import DrawingView


class OntoStepPresentation:
    """
    Declare OntoSTEP / STP2OWL presentation entities.

    A sheet is a ``presentation_area``, each view drawn on it a
    ``presentation_view``, and a ``representation_relationship`` relates
    the area (``rep_1``) to each of its views (``rep_2``).
    """

    @staticmethod
    def presentation_area(graph: Graph, area: URIRef, name: str) -> None:
        step: Namespace = DrawingViewNamespaces.STEP
        graph.add((area, RDF.type, step.presentation_area))
        graph.add((area, step.name, Literal(name, datatype=XSD.string)))

    @staticmethod
    def presentation_view(
        graph: Graph, node: URIRef, view: DrawingView, geometry: URIRef
    ) -> None:
        """
        Declare a view with what is known of it, by properties other
        vocabularies already define: the kind (``dcterms:type``), the scale
        (``skos:notation``) and the boundary, a WKT polygon of the geometry
        (``omg:hasGeometry``, ``geo:asWKT``). A scale the sheet does not state is not declared.
        """
        step: Namespace = DrawingViewNamespaces.STEP
        graph.add((node, RDF.type, step.presentation_view))
        graph.add((node, step.name, Literal(view.title, datatype=XSD.string)))
        graph.add((node, DCTERMS.type, Literal(view.kind.value, datatype=XSD.string)))
        if view.scale is not None:
            graph.add((node, SKOS.notation, Literal(view.scale, datatype=XSD.string)))
        boundary = view.boundary
        wkt: str = (
            f"POLYGON(({boundary.min_x!r} {boundary.min_y!r}, "
            f"{boundary.max_x!r} {boundary.min_y!r}, "
            f"{boundary.max_x!r} {boundary.max_y!r}, "
            f"{boundary.min_x!r} {boundary.max_y!r}, "
            f"{boundary.min_x!r} {boundary.min_y!r}))"
        )
        graph.add((node, DrawingViewNamespaces.OMG.hasGeometry, geometry))
        graph.add(
            (
                geometry,
                DrawingViewNamespaces.GEO.asWKT,
                Literal(wkt, datatype=DrawingViewNamespaces.GEO.wktLiteral),
            )
        )

    @staticmethod
    def representation_relationship(
        graph: Graph,
        relationship: URIRef,
        area: URIRef,
        view: URIRef,
    ) -> None:
        step: Namespace = DrawingViewNamespaces.STEP
        graph.add((relationship, RDF.type, step.representation_relationship))
        graph.add((relationship, step.rep_1, area))
        graph.add((relationship, step.rep_2, view))
