from typing import Any, List, Optional, Tuple

Point = Tuple[float, float]


class IfcStoreyGeometry:
    """
    Where an IfcBuildingStorey is, in metres: its height and its footprint.

    The height is the Z of its object placement in the world. The footprint is the bounding box, in plan (X and Y only), of
    the geometry of its own representation, in the world. A storey without a placement has no height and a storey without a representation
    has no footprint: there is nothing to compare for it, and the functions say so by returning None.
    """

    @classmethod
    def elevation(cls, storey: Any) -> Optional[float]:
        import ifcopenshell.util.placement
        import ifcopenshell.util.unit

        if storey.ObjectPlacement is None:
            return None
        scale: float = float(ifcopenshell.util.unit.calculate_unit_scale(storey.file))

        return float(ifcopenshell.util.placement.get_local_placement(storey.ObjectPlacement)[2][3]) * scale

    @classmethod
    def footprint(cls, storey: Any) -> Optional[List[Point]]:
        import ifcopenshell.geom

        if storey.Representation is None:
            return None
        settings: Any = ifcopenshell.geom.settings()
        settings.set("use-world-coords", True)
        shape: Any = ifcopenshell.geom.create_shape(settings, storey)
        verts: Any = shape.geometry.verts
        points: List[Point] = [(float(verts[i]), float(verts[i + 1])) for i in range(0, len(verts), 3)]

        xs: List[float] = [point[0] for point in points]
        ys: List[float] = [point[1] for point in points]

        return [(min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys))]

    @classmethod
    def box(cls, polygon: List[Point]) -> List[float]:
        """The bounding box of a footprint as ``[minX, minY, maxX, maxY]``."""
        return [polygon[0][0], polygon[0][1], polygon[2][0], polygon[2][1]]

    @classmethod
    def rectangle(cls, box: List[float]) -> List[Point]:
        """The footprint, counterclockwise, of a bounding box ``[minX, minY, maxX, maxY]``."""
        return [(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])]

    @classmethod
    def overlap(cls, one: List[Point], other: List[Point]) -> float:
        """The area, in square metres, the two footprints have in common."""
        return cls._area(cls._clip(one, other))

    @classmethod
    def area(cls, polygon: List[Point]) -> float:
        return cls._area(polygon)

    @staticmethod
    def _cross(o: Point, a: Point, b: Point) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    @classmethod
    def _clip(cls, subject: List[Point], clipper: List[Point]) -> List[Point]:
        """The part of a convex polygon inside another (Sutherland-Hodgman); both counterclockwise."""
        output: List[Point] = list(subject)
        for index in range(len(clipper)):
            if not output:
                break
            a: Point = clipper[index]
            b: Point = clipper[(index + 1) % len(clipper)]
            source: List[Point] = output
            output = []
            for position in range(len(source)):
                current: Point = source[position]
                previous: Point = source[position - 1]
                inside_current: bool = cls._cross(a, b, current) >= 0
                inside_previous: bool = cls._cross(a, b, previous) >= 0
                if inside_current != inside_previous:
                    output.append(cls._meet(previous, current, a, b))
                if inside_current:
                    output.append(current)

        return output

    @staticmethod
    def _meet(p: Point, q: Point, a: Point, b: Point) -> Point:
        d1: Point = (q[0] - p[0], q[1] - p[1])
        d2: Point = (b[0] - a[0], b[1] - a[1])
        t: float = ((a[0] - p[0]) * d2[1] - (a[1] - p[1]) * d2[0]) / (d1[0] * d2[1] - d1[1] * d2[0])

        return (p[0] + t * d1[0], p[1] + t * d1[1])

    @staticmethod
    def _area(polygon: List[Point]) -> float:
        if len(polygon) < 3:
            return 0.0

        return abs(sum(polygon[i][0] * polygon[(i + 1) % len(polygon)][1] - polygon[(i + 1) % len(polygon)][0] * polygon[i][1] for i in range(len(polygon)))) / 2.0
