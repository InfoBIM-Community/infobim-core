import re
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Set, Tuple

from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.ifc.adapter.element_property_set_update import IfcElementPropertySetUpdate


class FederatedPaperScale:
    """
    Change the scale a federated page of a PDF, or a federated image, is drawn at.

    The paper takes ``denominator`` times its own size of the building, so its scale is not only a text of the ``EPset_Drawing`` of
    the annotation: when it changes, the geometry of the annotation (its box, the outline of the paper and the origin of the drawing)
    is resized with it, from the lower left corner of the paper, which stays where the person put it. ``Scale`` (``1/100``) and
    ``HumanScale`` (``1:100``) say the same scale, so changing one changes both.

    The layouts of a DXF or a DWG are not resized: their size is the one of what they frame of the model, whatever the scale of the sheet.
    """

    PDF_SUFFIX: ClassVar[str] = ".pdf"
    IMAGE_SUFFIXES: ClassVar[Tuple[str, ...]] = (".png", ".jpg", ".jpeg", ".webp")
    PSET: ClassVar[str] = "EPset_Drawing"
    #: How each property writes the scale, by its name: what is between the 1 and the denominator.
    SEPARATORS: ClassVar[Dict[str, str]] = {"Scale": "/", "HumanScale": ":"}

    @classmethod
    def handles(cls, project_path: Path, guid: str, set_name: str, changes: Dict[str, str]) -> bool:
        """Whether the changes are to the scale of a page of a PDF, or of an image, of the federation."""
        if set_name != cls.PSET or not any(name in changes for name in cls.SEPARATORS):
            return False
        return any(
            entry["guid"] == guid
            and entry["layout"] is not None
            and Path(entry["layout"]["drawing"]).suffix.lower() in (cls.PDF_SUFFIX, *cls.IMAGE_SUFFIXES)
            for entry in IfcElementIndex.read(project_path)
        )

    @classmethod
    def apply(cls, annotation: Any, changes: Dict[str, str]) -> List[str]:
        """
        Resize the annotation to the scale of the changes, and write the changes in its ``EPset_Drawing``; says which properties changed.

        Raises:
            ValueError: a scale is not written as its property writes it, the two scales of the changes, or the two the annotation has,
                are not the same, or the annotation has no scale or no geometry to resize.
        """
        import ifcopenshell.util.element

        stored: Dict[str, Any] = ifcopenshell.util.element.get_psets(annotation).get(cls.PSET, {})
        before: int = cls._denominator({name: str(stored[name]) for name in cls.SEPARATORS if name in stored}, "the drawing has")
        after: int = cls._denominator({name: changes[name] for name in cls.SEPARATORS if name in changes}, "were asked")
        if after != before:
            cls._resize(annotation, after / before)
        scales: Dict[str, str] = {name: f"1{separator}{after}" for name, separator in cls.SEPARATORS.items()}
        return IfcElementPropertySetUpdate.apply(annotation, cls.PSET, {**changes, **scales})

    @classmethod
    def _denominator(cls, scales: Dict[str, str], whose: str) -> int:
        found: Set[int] = set()
        for name, text in scales.items():
            separator: str = cls.SEPARATORS[name]
            match: Optional["re.Match[str]"] = re.fullmatch(rf"1{separator}([1-9][0-9]*)", text.strip())
            if match is None:
                raise ValueError(f"The {name} {text!r} is not of the form 1{separator}<number>, as 1{separator}100.")
            found.add(int(match.group(1)))
        if len(found) != 1:
            raise ValueError(f"The scales that {whose} have to be one, and they are {scales}.")
        return found.pop()

    @staticmethod
    def _resize(annotation: Any, factor: float) -> None:
        """Multiply by the factor what the representations of the annotation measure on the paper; the thickness of the box is not of the paper."""
        if annotation.Representation is None:
            raise ValueError(f"The drawing {annotation.GlobalId} has no geometry to resize.")
        points: Dict[int, Any] = {}
        for representation in annotation.Representation.Representations:
            for item in representation.Items:
                if item.is_a("IfcBoundingBox"):
                    points[item.Corner.id()] = item.Corner
                    item.XDim = item.XDim * factor
                    item.YDim = item.YDim * factor
                elif item.is_a("IfcPolyline"):
                    points.update({point.id(): point for point in item.Points})
                elif item.is_a("IfcCartesianPoint"):
                    points[item.id()] = item
                else:
                    raise ValueError(f"The drawing {annotation.GlobalId} has an {item.is_a()}, which cannot be resized.")
        for point in points.values():
            point.Coordinates = tuple(float(value) * factor for value in point.Coordinates)
