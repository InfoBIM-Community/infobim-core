"""Propose applicability facets from one IFC element."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from infobim.ifc.adapter.element import IfcElementEntity
from infobim.ifc.adapter.element_values import IfcValueText
from infobim.specification.adapter.record import ElementRecord
from infobim.specification.adapter.runtime import ifc_classification_util, ifc_element_util


class FromElement:
    """Facets a rule editor can offer after the user picks an element."""

    ATTRIBUTES: List[str] = ["Name", "Description", "ObjectType", "Tag", "PredefinedType"]

    @classmethod
    def propose(cls, project_path: Path, guid: str, model_path: Optional[Path] = None) -> Dict[str, Any]:
        """
        Applicability facets taken from the element's class, attributes, properties, classification and material.

        Raises:
            LookupError: no model of the project holds the GlobalId.
        """
        located = IfcElementEntity.locate(project_path, guid, model_path)
        if located is None:
            where: str = f"the model {model_path}" if model_path else "the models or the federation of the project"
            raise LookupError(f"No entity has the GlobalId {guid} in {where}.")
        path, _model, element = located
        relative: str
        try:
            relative = path.resolve().relative_to(project_path.resolve()).as_posix()
        except ValueError:
            relative = str(path)
        applicability: Dict[str, Any] = {"entity": {"name": element.is_a().upper()}}
        predefined: Optional[str] = ElementRecord._predefined_type(element)
        if predefined and predefined not in {"NOTDEFINED", "USERDEFINED"}:
            applicability["entity"]["predefinedType"] = predefined
        attributes: List[Dict[str, Any]] = []
        choices: List[Dict[str, Any]] = [
            {
                "facet": "entity",
                "label": "Class",
                "name": element.is_a().upper(),
                "predefinedType": applicability["entity"].get("predefinedType"),
            }
        ]
        for name in cls.ATTRIBUTES:
            value: Any = getattr(element, name, None)
            texts: List[str] = [text for text in IfcValueText.of(value) if text]
            if not texts:
                continue
            attributes.append({"name": name, "value": texts[0]})
            choices.append({"facet": "attribute", "label": name, "name": name, "value": texts[0]})
        if attributes:
            applicability["attribute"] = attributes
        properties: List[Dict[str, Any]] = []
        sets: Dict[str, Dict[str, Any]] = ifc_element_util().get_psets(element)
        for set_name in sorted(sets):
            for property_name, raw in sets[set_name].items():
                if property_name == "id":
                    continue
                texts = [text for text in IfcValueText.of(raw) if text]
                if not texts:
                    continue
                item: Dict[str, Any] = {
                    "propertySet": set_name,
                    "baseName": property_name,
                    "value": texts[0],
                }
                properties.append(item)
                choices.append(
                    {
                        "facet": "property",
                        "label": f"{property_name} ({set_name})",
                        "propertySet": set_name,
                        "baseName": property_name,
                        "value": texts[0],
                    }
                )
        if properties:
            applicability["property"] = properties
        classifications: List[Dict[str, Any]] = []
        for reference in ifc_classification_util().get_references(element):
            system_name: Optional[str] = cls._classification_system(reference)
            identification: Any = getattr(reference, "Identification", None) or getattr(reference, "ItemReference", None)
            value = str(identification or getattr(reference, "Name", None) or "")
            if not system_name:
                continue
            item = {"system": system_name}
            if value:
                item["value"] = value
            classifications.append(item)
            choices.append(
                {
                    "facet": "classification",
                    "label": f"{system_name} {value}".strip(),
                    "system": system_name,
                    "value": value or None,
                }
            )
        if classifications:
            applicability["classification"] = classifications
        material: Optional[str] = ElementRecord._material_value(element)
        if material:
            applicability["material"] = [{"value": material}]
            choices.append({"facet": "material", "label": material, "value": material})
        container: Any = ifc_element_util().get_container(element)
        if container is not None:
            applicability["partOf"] = [{"entity": {"name": container.is_a().upper()}}]
            choices.append(
                {
                    "facet": "partOf",
                    "label": container.is_a(),
                    "name": container.is_a().upper(),
                    "global_id": str(container.GlobalId),
                }
            )
        record: Dict[str, Any] = ElementRecord.of(element, relative, applicability)
        requirements: Dict[str, Any] = {}
        if properties:
            requirements["property"] = [
                {"propertySet": item["propertySet"], "baseName": item["baseName"], "cardinality": "required"}
                for item in properties
            ]
        return {
            "global_id": record["global_id"],
            "name": record["name"],
            "ifc_class": record["ifc_class"],
            "storey": record["storey"],
            "model": relative,
            "applicability": applicability,
            "requirements": requirements,
            "choices": choices,
        }

    @staticmethod
    def _classification_system(reference: Any) -> Optional[str]:
        source: Any = getattr(reference, "ReferencedSource", None)
        while source is not None:
            if source.is_a("IfcClassification"):
                name: Any = getattr(source, "Name", None)
                return str(name) if name else None
            source = getattr(source, "ReferencedSource", None)
        return None
