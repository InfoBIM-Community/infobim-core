import json
import math
import uuid
from pathlib import Path
from typing import Any, Callable, ClassVar, Dict, List, NamedTuple, Optional, Set, Tuple

import ezdxf
from ezdxf import units as dxf_units

from infobim.drawing.adapter.paper_scale import FederatedPaperScale
from infobim.drawing.adapter.transformation_payload import TransformationPayloadPath
from infobim.drawing.adapter.view_viewport import DxfViewportRegions
from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.ifc.adapter.element_location import IfcElementLocation
from infobim.ifc.adapter.file_validation import IfcFileValidation
from infobim.ifc.adapter.project_contexts import IfcProjectContexts
from infobim.ifc.adapter.stand_in import IfcStandIn
from infobim.ifc.adapter.storey_index import IfcStoreyIndex
from infobim.ifc.adapter.triple_model import IfcModelFromTriples
from infobim.project.plugin.check.is_federated_directory_ready.check import federated_directory

class Region(NamedTuple):
    """
    What a layout frames of the model: the corners of a rectangle, in the units of the drawing.

    A viewport of a sheet is on paper, and ``paper_per_model`` is how many units of that paper one unit of the drawing takes in it. The
    model space is not on paper, and has none.
    """

    min_x: float
    min_y: float
    max_x: float
    max_y: float
    paper_per_model: Optional[float]


class FederatedDrawingViews:
    """
    Put one layout of a drawing in the federation, as an element of it.

    A layout is the model space (``Model``) or a sheet of the drawing, a paper
    space layout. What it frames of the model are its regions: the model space
    is one region, its extent, and a sheet has one for each of its viewports
    that looks at the model.

    The layout is federated as the elements of an IFC model are: nothing of the
    drawing is copied, and an IFC file, named by the GlobalId of the element, is
    put in the federated directory and indexed in the index of the elements, so
    that it is in the tree of the federation and in what is joined under a place.
    The file has the project, the stand-in of the storey of the federation the
    layout is in, which is in the building and the site the other elements of
    that storey are in, and an ``IfcAnnotation`` contained in that stand-in. The
    annotation refers to the drawing, in the project, by its path from the root of
    the project, and to only that layout of it, by the identification of the
    reference. It is placed at the lower left corner (minimum X and Y) of its
    regions, relative to the placement of the storey, so its height is the
    storey's; a storey that has no placement is not placed in space and gives
    no frame, so then the corner is in the world, as what is in that storey is,
    at height zero. Its geometry is the box that bounds the regions, an
    ``IfcBoundingBox``, the outline of each region, a closed ``IfcPolyline``,
    and the origin of the drawing, an ``IfcCartesianPoint``, in the coordinates
    of the annotation. The origin is kept there because the placement is not
    where to read it from: it is where the person put the annotation, and moving
    it moves the corner, and the drawing with it, but never where the origin of
    the drawing is in the annotation.

    A sheet says its scale in the ``EPset_Drawing`` of the annotation, which
    is how Bonsai and IfcOpenShell say the scale of a drawing: ``Scale`` is the
    fraction, ``1/100``, and ``HumanScale`` how it is written, ``1:100``. The
    viewports of a sheet have scales of their own, and the one of the sheet is
    the one most of its paper is drawn at, the one the viewports that take most
    of it have. When two scales take the same paper, or the drawing does not
    say the units its scale is in, there is none to say and the annotation has
    no ``EPset_Drawing``: a scale is not made up. The model space is not drawn
    at a scale.
    """

    THICKNESS_METRES: ClassVar[float] = 0.001
    REGION_KEYS: ClassVar[Tuple[str, ...]] = ("minX", "minY", "maxX", "maxY")
    PAPER_KEY: ClassVar[str] = "paperPerModel"
    ORIGIN_IDENTIFIER: ClassVar[str] = "DrawingOrigin"

    @classmethod
    def regions_of(cls, text: str) -> List[Region]:
        """
        The regions a JSON array of objects ``{"minX", "minY", "maxX", "maxY"}`` says, in the units of the drawing, and for a viewport of a
        sheet also its ``"paperPerModel"``: how many units of paper one unit of the drawing takes in it.

        Raises:
            ValueError: the text is not that array, it has no region, a corner is not a finite number, or a ``paperPerModel`` is not a
                finite number above zero.
        """
        try:
            parsed: Any = json.loads(text)
        except json.JSONDecodeError as error:
            raise ValueError(f"The regions are not JSON: {error}") from error
        if not isinstance(parsed, list) or not parsed:
            raise ValueError(f"The regions have to be an array with at least one region: {text}")
        return [cls._region_of(each) for each in parsed]

    @classmethod
    def _region_of(cls, parsed: Any) -> Region:
        corners: Set[str] = set(cls.REGION_KEYS)
        if not isinstance(parsed, dict) or set(parsed) not in (corners, corners | {cls.PAPER_KEY}):
            raise ValueError(
                f"A region has to be an object with exactly {', '.join(cls.REGION_KEYS)}, and {cls.PAPER_KEY} too when it is a viewport of a sheet: {parsed!r}"
            )
        values: Dict[str, Any] = parsed
        for key in values:
            if isinstance(values[key], bool) or not isinstance(values[key], (int, float)) or not math.isfinite(values[key]):
                raise ValueError(f"The {key} of a region is not a finite number: {values[key]!r}")
        if cls.PAPER_KEY in values and not values[cls.PAPER_KEY] > 0:
            raise ValueError(f"The {cls.PAPER_KEY} of a region has to be above zero: {values[cls.PAPER_KEY]!r}")
        return Region(
            float(values["minX"]), float(values["minY"]), float(values["maxX"]), float(values["maxY"]),
            float(values[cls.PAPER_KEY]) if cls.PAPER_KEY in values else None,
        )

    @classmethod
    def federate(
        cls, container: Path, drawing: Path, units_source: Path, title: str, storey: str,
        layout: str, regions: List[Region],
    ) -> Path:
        """
        ``units_source`` is the DXF of the drawing: the drawing itself, or what a DWG was converted into.
        ``layout`` is ``Model`` or the name of a sheet of the drawing.
        ``regions`` are what the layout frames of the model, in the units of the drawing: the extent of the model space, or the window of
        each viewport of a sheet, which says how it is drawn on paper.

        Raises:
            FileNotFoundError: the file of the storey is not in the project.
            LookupError: the file of the storey has not the storey, or no other element of the
                federation is in the storey.
            ValueError: the storey is not one of the federation, or its elements are in more than one
                building of it; the drawing is not in the project; the drawing has no such
                layout; there is no region, or one has no area; a region of the model space is
                on paper, or one of a sheet is not; the DXF does not declare its
                drawing units; the project declares no length unit; or the file made is not valid.
        """
        if container not in drawing.parents:
            raise ValueError(f"The drawing {drawing} is not in the project {container}.")
        if not regions:
            raise ValueError(f"The layout {layout!r} frames no region of the model, so there is nothing of it to place.")
        for region in regions:
            if not (region[0] < region[2] and region[1] < region[3]):
                raise ValueError(f"The region {region} has no area.")
        entries: List[Dict[str, Any]] = [
            entry for entry in IfcStoreyIndex.read(container) if entry["guid"] == storey
        ]
        if len(entries) != 1:
            raise ValueError(f"{storey!r} is not a storey of the federation.")
        storey_file: Path = container / entries[0]["file"]
        if not storey_file.is_file():
            raise FileNotFoundError(f"The file of the storey {storey} is not in the project: {storey_file}")
        document: Any = ezdxf.readfile(str(units_source))
        names: List[str] = list(document.layouts.names())
        if layout not in names:
            raise ValueError(f"The drawing {drawing.name} has no layout {layout!r}; it has {', '.join(repr(name) for name in names)}.")
        on_paper: List[Region] = [region for region in regions if region.paper_per_model is not None]
        if document.layouts.get(layout).is_modelspace and on_paper:
            raise ValueError(f"The model space is not drawn on paper, so its regions are not on it: {on_paper}")
        if not document.layouts.get(layout).is_modelspace and len(on_paper) != len(regions):
            raise ValueError(
                f"The regions of the sheet {layout!r} are its viewports, which are drawn on paper, and these are not: "
                f"{[region for region in regions if region.paper_per_model is None]}"
            )

        directory: Path = federated_directory(container)
        directory.mkdir(parents=True, exist_ok=True)
        guid: str = cls._guid(storey, TransformationPayloadPath.identifier_for(drawing), layout)
        ifc: Path = directory / f"{guid}.ifc"
        # The drawing as the layout refers to it, and as the index says it: by its path from the root of the project.
        path: str = drawing.relative_to(container).as_posix()
        # Written under another name, and taken as the file of the layout only when it is valid: a file that is not is never the one the index says.
        pending: Path = ifc.with_name(ifc.name + ".tmp")
        try:
            cls._annotate(
                container, storey_file, pending, storey, title, layout, regions, path, guid,
                lambda metres_per_unit: cls._to_ifc_units(document, metres_per_unit),
                lambda: cls._sheet_scale(document, layout, regions),
            )
            IfcFileValidation.check(pending)
            pending.replace(ifc)
        finally:
            pending.unlink(missing_ok=True)
        cls._index(container, ifc, guid, path, layout)
        return ifc

    @classmethod
    def federate_paper(
        cls, container: Path, file: Path, identification: str, title: str, storey: str, denominator: int, paper_width_mm: float, paper_height_mm: float,
    ) -> Path:
        """
        Put a page of a PDF, or an image, in the federation as a layout is put: the same annotation, in the storey, that refers to the file by its
        path from the root of the project and to only that page by the identification of the reference (the number of the page, ``1`` for an image),
        indexed as a layout of the file. What it frames is the paper, ``paper_width_mm`` by ``paper_height_mm`` of paper, drawn at ``1:denominator``,
        so it takes ``denominator`` times that of the building, from its lower left corner, and it says that scale in its ``EPset_Drawing``.

        Raises:
            FileNotFoundError: the file is not in the project, or the file of the storey is not.
            LookupError: as ``federate`` raises it.
            ValueError: the file is not in the project, the size of the paper is not above zero, the storey is not one of the federation, the
                project declares no length unit, or the file made is not valid.
        """
        if container not in file.parents:
            raise ValueError(f"The drawing {file} is not in the project {container}.")
        if not file.is_file():
            raise FileNotFoundError(f"The drawing {file} is not in the project.")
        for size in (paper_width_mm, paper_height_mm):
            if not (math.isfinite(size) and size > 0):
                raise ValueError(f"The size of the paper has to be above zero: {paper_width_mm} by {paper_height_mm} mm.")
        entries: List[Dict[str, Any]] = [entry for entry in IfcStoreyIndex.read(container) if entry["guid"] == storey]
        if len(entries) != 1:
            raise ValueError(f"{storey!r} is not a storey of the federation.")
        storey_file: Path = container / entries[0]["file"]
        if not storey_file.is_file():
            raise FileNotFoundError(f"The file of the storey {storey} is not in the project: {storey_file}")

        # The unit of what is placed is the millimetre of the building, so that the corner of the paper is the origin of the drawing.
        regions: List[Region] = [Region(0.0, 0.0, paper_width_mm * denominator, paper_height_mm * denominator, None)]
        directory: Path = federated_directory(container)
        directory.mkdir(parents=True, exist_ok=True)
        guid: str = cls._guid(storey, TransformationPayloadPath.identifier_for(file), identification)
        ifc: Path = directory / f"{guid}.ifc"
        path: str = file.relative_to(container).as_posix()
        pending: Path = ifc.with_name(ifc.name + ".tmp")
        try:
            cls._annotate(
                container, storey_file, pending, storey, title, identification, regions, path, guid,
                lambda metres_per_unit: 0.001 / metres_per_unit,
                lambda: f"1:{denominator}",
            )
            IfcFileValidation.check(pending)
            pending.replace(ifc)
        finally:
            pending.unlink(missing_ok=True)
        cls._index(container, ifc, guid, path, identification)
        return ifc

    @staticmethod
    def _guid(storey: str, drawing: str, layout: str) -> str:
        import ifcopenshell.guid

        return ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, f"urn:infobim:drawing-layout/{storey}/{drawing}/{layout}").hex)

    @classmethod
    def _index(cls, container: Path, ifc: Path, guid: str, drawing: str, layout: str) -> None:
        """
        Index the annotation of the file, with where it is in the spatial hierarchy, which is what puts it in the tree of the
        federation, and with the drawing and the layout it is, which is what tells that the layout is federated.
        """
        import ifcopenshell

        # The file stays referenced: an entity of a file that is released is dangling.
        model: Any = ifcopenshell.open(str(ifc))
        annotation: Any = model.by_guid(guid)
        IfcElementIndex.add(container, {
            "guid": guid,
            "name": annotation.Name,
            "ifc_class": str(annotation.is_a()),
            "file": ifc.resolve().relative_to(container.resolve()).as_posix(),
            "layout": {"drawing": drawing, "name": layout},
            "phase": None,
            **IfcElementLocation.of(annotation),
        })

    @classmethod
    def _annotate(
        cls, container: Path, storey_file: Path, destination: Path, storey_guid: str, title: str, layout: str,
        regions: List[Region], drawing: str, guid: str,
        to_ifc_units: Callable[[float], float], sheet_scale_of: Callable[[], Optional[str]],
    ) -> None:
        """
        Write the IFC file of the annotation. ``to_ifc_units`` says how many IFC length units one unit of the drawing is, from how many
        metres one IFC length unit is, and ``sheet_scale_of`` the scale of the whole sheet, ``1:100``, or none when there is none to say.
        """
        import ifcopenshell
        import ifcopenshell.api
        import ifcopenshell.guid
        import ifcopenshell.util.unit

        source: Any = ifcopenshell.open(str(storey_file))
        storeys: List[Any] = [each for each in source.by_type("IfcBuildingStorey") if each.GlobalId == storey_guid]
        if len(storeys) != 1:
            raise LookupError(f"{storey_file.name} has {len(storeys)} IfcBuildingStorey {storey_guid}, and it has to have exactly one.")
        original: Any = storeys[0]

        model: Any = IfcModelFromTriples().create(container, str(source.schema_identifier))
        if ifcopenshell.util.unit.get_project_unit(model, "LENGTHUNIT") is None:
            raise ValueError("The project declares no length unit, so the layout cannot be placed in an IFC file.")
        metres_per_unit: float = ifcopenshell.util.unit.calculate_unit_scale(model)
        scale: float = to_ifc_units(metres_per_unit)
        scaled: List[Tuple[float, float, float, float]] = [
            (region.min_x * scale, region.min_y * scale, region.max_x * scale, region.max_y * scale) for region in regions
        ]
        min_x: float = min(region[0] for region in scaled)
        min_y: float = min(region[1] for region in scaled)
        max_x: float = max(region[2] for region in scaled)
        max_y: float = max(region[3] for region in scaled)
        context: Any = ifcopenshell.api.run("context.add_context", model, context_type="Model")
        IfcProjectContexts.register(model)

        annotation: Any = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcAnnotation", name=title)
        annotation.GlobalId = guid
        ifcopenshell.api.run(
            "spatial.assign_container", model, products=[annotation],
            relating_structure=cls._stand_in(container, model, annotation, storey_guid),
        )
        # The frame of the storey is its placement, with the ones it is relative to, as the file of the storey has them. A storey that has no
        # placement is not placed in space and gives no frame: what is in it is placed in the world, and so is the layout.
        frame: Any = None if original.ObjectPlacement is None else model.add(original.ObjectPlacement)
        annotation.ObjectPlacement = model.createIfcLocalPlacement(
            frame,
            model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((min_x, min_y, 0.0))),
        )
        box: Any = model.createIfcBoundingBox(
            model.createIfcCartesianPoint((0.0, 0.0, 0.0)),
            max_x - min_x,
            max_y - min_y,
            cls.THICKNESS_METRES / metres_per_unit,
        )
        # The outline of each region, from the corner of the annotation: what the layout frames, and nothing else of the model.
        outlines: List[Any] = [
            model.createIfcPolyline([
                model.createIfcCartesianPoint((x - min_x, y - min_y, 0.0))
                for x, y in ((left, bottom), (right, bottom), (right, top), (left, top), (left, bottom))
            ])
            for left, bottom, right, top in scaled
        ]
        # The origin of the drawing, in the coordinates of the annotation: the corner of the regions is the origin of the annotation, so the
        # origin of the drawing is as far from it, the other way, as the corner is from the origin of the drawing.
        origin: Any = model.createIfcCartesianPoint((-min_x, -min_y, 0.0))
        annotation.Representation = model.createIfcProductDefinitionShape(
            None, None, [
                model.createIfcShapeRepresentation(context, "Box", "BoundingBox", [box]),
                model.createIfcShapeRepresentation(context, "Annotation", "Curve3D", outlines),
                model.createIfcShapeRepresentation(context, cls.ORIGIN_IDENTIFIER, "Point", [origin]),
            ]
        )

        reference: Any = model.createIfcDocumentReference(Location=drawing, Identification=layout, Name=title)
        model.createIfcRelAssociatesDocument(
            ifcopenshell.guid.new(), None, None, None, [annotation], reference
        )
        sheet_scale: Optional[str] = sheet_scale_of()
        if sheet_scale is not None:
            cls._say_scale(model, annotation, sheet_scale)
        model.write(str(destination))

    @classmethod
    def _sheet_scale(cls, document: Any, layout: str, regions: List[Region]) -> Optional[str]:
        """
        The scale the whole sheet is drawn at, as ``1:100``: the one most of its paper is drawn at.

        The viewports of a sheet, the regions of the layout, are at scales of their own. The paper a viewport takes is its region, which
        is the paper over ``paper_per_model``, times ``paper_per_model`` on each side, and the scale of the sheet is the one whose
        viewports take the most paper together.

        It is None when there is none to say: the layout is the model space, which is not drawn at a scale, the drawing does not say the
        units its scale is in, or two scales take the same paper.
        """
        if document.layouts.get(layout).is_modelspace:
            return None
        paper: Dict[Optional[str], float] = {}
        for region in regions:
            if region.paper_per_model is None:
                continue
            scale: Optional[str] = DxfViewportRegions.scale_of(document, layout, region.paper_per_model)
            taken: float = (region.max_x - region.min_x) * (region.max_y - region.min_y) * region.paper_per_model ** 2
            paper[scale] = paper.get(scale, 0.0) + taken
        ranked: List[Tuple[Optional[str], float]] = sorted(paper.items(), key=lambda each: each[1], reverse=True)
        if not ranked or (len(ranked) > 1 and math.isclose(ranked[0][1], ranked[1][1], rel_tol=1e-6)):
            return None
        return ranked[0][0]

    @classmethod
    def _say_scale(cls, model: Any, annotation: Any, scale: str) -> None:
        """
        Put the scale of the sheet in the ``EPset_Drawing`` of the annotation, the way Bonsai reads it: ``Scale`` is the fraction, ``1/100``,
        and ``HumanScale`` is how it is written, ``1:100``.
        """
        import ifcopenshell.guid

        numerator, denominator = scale.split(":")
        values: Dict[str, str] = {"Scale": f"{numerator}/{denominator}", "HumanScale": scale}
        properties: List[Any] = [
            model.createIfcPropertySingleValue(name, None, model.create_entity("IfcLabel", value), None) for name, value in values.items()
        ]
        pset: Any = model.createIfcPropertySet(ifcopenshell.guid.new(), None, FederatedPaperScale.PSET, None, properties)
        model.createIfcRelDefinesByProperties(ifcopenshell.guid.new(), None, None, None, [annotation], pset)

    @classmethod
    def _stand_in(cls, container: Path, model: Any, annotation: Any, storey_guid: str) -> Any:
        """
        The stand-in of the storey of the federation, in the model, for the annotation to be contained in.

        It is copied from another element of the storey, so that it points to the file of the storey as theirs do, and is in the building
        and the site they are in: what is joined under a place has one storey, in one building, and not a storey in two.

        Raises:
            LookupError: no other element of the federation is in the storey, so there is no building and site to put the layout in.
            ValueError: the elements of the storey are in more than one building or site.
        """
        siblings: List[Dict[str, Any]] = sorted(
            (
                entry for entry in IfcElementIndex.read(container)
                if entry["storey"] is not None and entry["storey"]["guid"] == storey_guid and entry["guid"] != annotation.GlobalId
            ),
            key=lambda entry: str(entry["guid"]),
        )
        if not siblings:
            raise LookupError(f"The storey {storey_guid} has no other element in the federation to take the building and the site of the layout from.")
        above: Set[Tuple[Any, Any]] = {
            (None if entry["site"] is None else entry["site"]["guid"], None if entry["building"] is None else entry["building"]["guid"])
            for entry in siblings
        }
        if len(above) > 1:
            raise ValueError(f"The storey {storey_guid} is in more than one building of the federation, and a layout is in one: {sorted(map(str, above))}.")

        return cls._copy_stand_in(model, storey_guid, container / siblings[0]["file"])

    @classmethod
    def _copy_stand_in(cls, model: Any, storey_guid: str, sibling_file: Path) -> Any:
        """The stand-in of the storey of the file of another element, with the ones above it, and what they say they point to, copied to the model."""
        import ifcopenshell
        import ifcopenshell.guid
        import ifcopenshell.util.schema

        sibling: Any = ifcopenshell.open(str(sibling_file))
        mark: str = f"{IfcStandIn.POINTER}{storey_guid}"
        stand_ins: List[Any] = [each for each in sibling.by_type("IfcBuildingStorey") if each.ObjectType == mark]
        if len(stand_ins) != 1:
            raise LookupError(f"{sibling_file.name} has {len(stand_ins)} stand-ins of the storey {storey_guid}, and it has to have exactly one.")
        projects: List[Any] = list(sibling.by_type("IfcProject"))
        if len(projects) != 1:
            raise LookupError(f"{sibling_file.name} has {len(projects)} IfcProject, and it has to have exactly one.")
        project: Any = model.by_type("IfcProject")[0]
        migrator: Any = ifcopenshell.util.schema.Migrator()
        migrator.migrated_ids[projects[0].id()] = project.id()

        chain: List[Any] = []
        node: Any = stand_ins[0]
        while not node.is_a("IfcProject"):
            chain.append(node)
            wholes: List[Any] = [relation.RelatingObject for relation in (node.Decomposes or []) if relation.is_a("IfcRelAggregates")]
            if len(wholes) != 1:
                raise LookupError(f"The stand-in {node.GlobalId} in {sibling_file.name} is decomposed by {len(wholes)} elements, and it is by one.")
            node = wholes[0]
        copies: List[Any] = [migrator.migrate(each, model) for each in chain]
        for each in chain:
            for relation in each.HasAssociations or []:
                if not relation.is_a("IfcRelAssociatesDocument"):
                    continue
                migrator.migrate(relation, model)
                for external in relation.RelatingDocument.ExternalReferenceForResources or []:
                    migrator.migrate(external, model)
        for each, copy, whole in zip(chain, copies, [*copies[1:], project]):
            model.create_entity(
                "IfcRelAggregates",
                GlobalId=ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, f"urn:infobim:stand-in-aggregate/{copy.GlobalId}").hex),
                RelatingObject=whole,
                RelatedObjects=[copy],
            )

        return copies[0]

    @classmethod
    def _to_ifc_units(cls, document: Any, ifc_metres_per_unit: float) -> float:
        """How many IFC length units one drawing unit is, from the units the DXF declares."""
        code: Any = document.header.get("$INSUNITS")
        if not isinstance(code, int) or code == 0:
            raise ValueError("The DXF does not declare its drawing units ($INSUNITS), so it cannot be placed in the IFC.")
        return dxf_units.conversion_factor(code, 6) / ifc_metres_per_unit
