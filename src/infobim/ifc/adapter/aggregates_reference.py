import uuid
from typing import Any, ClassVar, Dict, List

from infobim.ifc.adapter.original_reference import IfcOriginalFile
from infobim.ifc.adapter.stand_in import IfcStandIn


class IfcAggregatesReference:
    """
    The IfcRelAggregates relationships of an IFC element, kept in the copy of the element with references to the original.

    In its model the element is the whole of some elements, its parts (``IsDecomposedBy``), and it is a part of one whole
    (``Decomposes``). The copy is alone in its file, so each element it was related to is stood in for by an
    IfcBuildingElementProxy whose Tag is ``refersTo#<GlobalId of the element>``, and that stand-in has the reference to the
    original that ``IfcOriginalReference`` makes: the IFC file, the GlobalId, the name, the description and the class of the
    element it stands in for. Each relationship of the original is made again between the copy and the stand-ins, in the same
    direction, with the name and the description it has, and as an IfcRelAggregates. The GlobalIds of the stand-ins and of the
    relationships are made from the ones of the original, so that federating the element again gives the same ones.
    """

    PARTS: ClassVar[str] = "parts"
    WHOLE: ClassVar[str] = "whole"

    @classmethod
    def copy(cls, model: Any, copy: Any, element: Any, origin: IfcOriginalFile) -> List[Dict[str, str]]:
        """
        Make in the model the relationships of the element, between its copy, which is in the model, and the stand-ins for the
        elements it is related to.

        Returns what was kept, one entry for each element the copy is related to: the direction, and the GlobalId, the name and the
        class of the element.
        """
        stand_ins: Dict[str, Any] = {}
        kept: List[Dict[str, str]] = []

        def stand_in(other: Any, direction: str) -> Any:
            if str(other.GlobalId) not in stand_ins:
                stand_ins[str(other.GlobalId)] = IfcStandIn.get(model, element, other, origin)
                kept.append({
                    "direction": direction,
                    "global_id": str(other.GlobalId),
                    "name": str(other.Name or ""),
                    "ifc_class": str(other.is_a()),
                })
            return stand_ins[str(other.GlobalId)]

        for relation in cls._relations(element, "IsDecomposedBy"):
            model.create_entity(
                "IfcRelAggregates",
                GlobalId=cls._guid("aggregates", str(relation.GlobalId), str(element.GlobalId)),
                Name=relation.Name,
                Description=relation.Description,
                RelatingObject=copy,
                RelatedObjects=[stand_in(part, cls.PARTS) for part in relation.RelatedObjects],
            )
        for relation in cls._relations(element, "Decomposes"):
            model.create_entity(
                "IfcRelAggregates",
                GlobalId=cls._guid("aggregates", str(relation.GlobalId), str(element.GlobalId)),
                Name=relation.Name,
                Description=relation.Description,
                RelatingObject=stand_in(relation.RelatingObject, cls.WHOLE),
                RelatedObjects=[copy],
            )

        return kept

    @staticmethod
    def _relations(element: Any, inverse: str) -> List[Any]:
        return [relation for relation in list(getattr(element, inverse, None) or []) if relation.is_a("IfcRelAggregates")]

    @staticmethod
    def _guid(*parts: str) -> str:
        import ifcopenshell.guid

        return ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, "urn:infobim:" + "/".join(parts)).hex)
