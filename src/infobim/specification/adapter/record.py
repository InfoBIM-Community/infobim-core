"""One IFC element in the shape the rule editor consumes."""

from typing import Any, Dict, List, Optional

from infobim.ifc.adapter.element_location import IfcElementLocation
from infobim.ifc.adapter.element_values import IfcValueText
from infobim.specification.adapter.facets import FacetDocument
from infobim.specification.adapter.runtime import ifc_classification_util, ifc_element_util


class ElementRecord:
    """Identity, class, storey and the values that made a facet match."""

    @classmethod
    def of(cls, element: Any, model_path: str, applicability: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """The element as a table row, with the values of the applicability that caught it."""
        storey: Optional[Dict[str, Optional[str]]] = cls.storey(element)
        record: Dict[str, Any] = {
            "global_id": str(element.GlobalId),
            "name": str(getattr(element, "Name", None) or ""),
            "ifc_class": element.is_a(),
            "storey": storey,
            "model": model_path,
            "matched_values": cls.matched_values(element, applicability or {}),
        }
        return record

    @classmethod
    def storey(cls, element: Any) -> Optional[Dict[str, Optional[str]]]:
        """The building storey of the element, by GlobalId and name, or None."""
        util = ifc_element_util()
        node: Any = util.get_container(element)
        seen: set[int] = set()
        while node is not None and id(node) not in seen:
            seen.add(id(node))
            if node.is_a("IfcBuildingStorey"):
                return {"global_id": str(node.GlobalId), "name": str(node.Name or "")}
            parents: List[Any] = [
                relation.RelatingObject
                for relation in (getattr(node, "Decomposes", None) or [])
                if relation.is_a("IfcRelAggregates")
            ]
            node = parents[0] if parents else None
        try:
            places: Dict[str, Optional[Dict[str, Optional[str]]]] = IfcElementLocation.of(element)
        except (LookupError, ValueError):
            return None
        located: Optional[Dict[str, Optional[str]]] = places.get("storey")
        if located is None:
            return None
        return {"global_id": located.get("guid"), "name": located.get("name")}

    @classmethod
    def matched_values(cls, element: Any, applicability: Dict[str, Any]) -> List[Dict[str, Any]]:
        """The current values of the facets that selected the element."""
        values: List[Dict[str, Any]] = []
        if "entity" in applicability:
            entry: Dict[str, Any] = {
                "facet": "entity",
                "name": element.is_a(),
                "predefined_type": cls._predefined_type(element),
            }
            values.append(entry)
        for facet in applicability.get("property", []):
            pset: Optional[str] = FacetDocument.simple_text(facet.get("propertySet"))
            base: Optional[str] = FacetDocument.simple_text(facet.get("baseName"))
            values.append(
                {
                    "facet": "property",
                    "property_set": pset,
                    "base_name": base,
                    "value": cls._property_value(element, pset, base),
                }
            )
        for facet in applicability.get("attribute", []):
            name: Optional[str] = FacetDocument.simple_text(facet.get("name"))
            current: Any = getattr(element, name, None) if name else None
            texts: List[str] = IfcValueText.of(current)
            values.append({"facet": "attribute", "name": name, "value": texts[0] if texts else None})
        for facet in applicability.get("classification", []):
            values.append(
                {
                    "facet": "classification",
                    "system": FacetDocument.simple_text(facet.get("system")),
                    "value": cls._classification_value(element),
                }
            )
        for facet in applicability.get("material", []):
            values.append({"facet": "material", "value": cls._material_value(element)})
        for facet in applicability.get("partOf", []):
            container: Any = ifc_element_util().get_container(element)
            values.append(
                {
                    "facet": "partOf",
                    "ifc_class": container.is_a() if container is not None else None,
                    "name": str(getattr(container, "Name", None) or "") if container is not None else None,
                    "global_id": str(container.GlobalId) if container is not None else None,
                }
            )
        return values

    @staticmethod
    def _predefined_type(element: Any) -> Optional[str]:
        value: Any = getattr(element, "PredefinedType", None)
        if value in (None, ""):
            return None
        return str(value)

    @classmethod
    def _property_value(cls, element: Any, pset: Optional[str], base: Optional[str]) -> Optional[str]:
        if not pset or not base:
            return None
        sets: Dict[str, Dict[str, Any]] = ifc_element_util().get_psets(element)
        properties: Optional[Dict[str, Any]] = sets.get(pset)
        if properties is None or base not in properties:
            return None
        texts: List[str] = [text for text in IfcValueText.of(properties[base]) if text]
        return texts[0] if texts else None

    @classmethod
    def _classification_value(cls, element: Any) -> Optional[str]:
        references = ifc_classification_util().get_references(element)
        for reference in references:
            identification: Any = getattr(reference, "Identification", None) or getattr(reference, "ItemReference", None)
            if identification:
                return str(identification)
            name: Any = getattr(reference, "Name", None)
            if name:
                return str(name)
        return None

    @classmethod
    def _material_value(cls, element: Any) -> Optional[str]:
        materials = ifc_element_util().get_materials(element)
        for material in materials:
            name: Any = getattr(material, "Name", None)
            if name:
                return str(name)
        return None
