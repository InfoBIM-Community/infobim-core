"""IDS 1.0 applicability facets as JSON, XML and IDS documents."""

from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.etree import ElementTree as ET

IDS_NAMESPACE: str = "http://standards.buildingsmart.org/IDS"
ICS_NAMESPACE: str = "https://infobim.org/ICS"
XS_NAMESPACE: str = "http://www.w3.org/2001/XMLSchema"
FACET_ORDER: Tuple[str, ...] = (
    "entity",
    "partOf",
    "classification",
    "attribute",
    "property",
    "material",
)
IFC_VERSIONS: Tuple[str, ...] = ("IFC2X3", "IFC4", "IFC4X3_ADD2")


class FacetDocument:
    """Read and write IDS applicability facets."""

    @classmethod
    def normalize_applicability(cls, raw: Any) -> Dict[str, Any]:
        """
        The applicability as a mapping of facet lists.

        Raises:
            ValueError: the applicability is not a mapping, or a facet is malformed.
        """
        if raw is None:
            return {}
        if not isinstance(raw, dict):
            raise ValueError("Applicability is a JSON object of IDS facets.")
        unknown: List[str] = [key for key in raw if key not in FACET_ORDER]
        if unknown:
            raise ValueError(f"Unknown applicability facet(s): {', '.join(unknown)}.")
        result: Dict[str, Any] = {}
        if "entity" in raw and raw["entity"] is not None:
            result["entity"] = cls._entity(raw["entity"])
        for name in ("partOf", "classification", "attribute", "property", "material"):
            if name not in raw or raw[name] is None:
                continue
            items: Any = raw[name]
            if isinstance(items, dict):
                items = [items]
            if not isinstance(items, list):
                raise ValueError(f"The {name} facet is an object or a list of objects.")
            result[name] = [cls._facet(name, item) for item in items]
        return result

    @classmethod
    def applicability_from_xml(cls, node: Optional[ET.Element], namespace: str) -> Dict[str, Any]:
        """The applicability of an XML node, in the JSON shape."""
        if node is None:
            return {}
        result: Dict[str, Any] = {}
        entity: Optional[ET.Element] = node.find(cls._q(namespace, "entity"))
        if entity is not None:
            result["entity"] = cls._entity_from_xml(entity, namespace)
        for name in ("partOf", "classification", "attribute", "property", "material"):
            items: List[ET.Element] = list(node.findall(cls._q(namespace, name)))
            if items:
                result[name] = [cls._facet_from_xml(name, item, namespace) for item in items]
        return result

    @classmethod
    def write_applicability(cls, parent: ET.Element, applicability: Dict[str, Any], namespace: str) -> None:
        """Append the applicability facets to ``parent``."""
        if "entity" in applicability:
            cls._write_entity(ET.SubElement(parent, cls._q(namespace, "entity")), applicability["entity"], namespace)
        for name in ("partOf", "classification", "attribute", "property", "material"):
            for item in applicability.get(name, []):
                child: ET.Element = ET.SubElement(parent, cls._q(namespace, name))
                cls._write_facet(name, child, item, namespace)

    @classmethod
    def ids_xml_for_applicability(
        cls,
        applicability: Dict[str, Any],
        ifc_versions: Sequence[str],
        name: str = "Applicability",
    ) -> str:
        """A minimal IDS 1.0 document whose one specification has this applicability and no requirements."""
        ET.register_namespace("", IDS_NAMESPACE)
        ET.register_namespace("xs", XS_NAMESPACE)
        root: ET.Element = ET.Element(cls._q(IDS_NAMESPACE, "ids"))
        info: ET.Element = ET.SubElement(root, cls._q(IDS_NAMESPACE, "info"))
        ET.SubElement(info, cls._q(IDS_NAMESPACE, "title")).text = name
        specifications: ET.Element = ET.SubElement(root, cls._q(IDS_NAMESPACE, "specifications"))
        specification: ET.Element = ET.SubElement(specifications, cls._q(IDS_NAMESPACE, "specification"))
        specification.set("name", name)
        specification.set("ifcVersion", " ".join(ifc_versions))
        applicability_node: ET.Element = ET.SubElement(specification, cls._q(IDS_NAMESPACE, "applicability"))
        cls.write_applicability(applicability_node, applicability, IDS_NAMESPACE)
        ET.SubElement(specification, cls._q(IDS_NAMESPACE, "requirements"))
        return ET.tostring(root, encoding="unicode")

    @classmethod
    def _entity(cls, raw: Any) -> Dict[str, Any]:
        if not isinstance(raw, dict) or "name" not in raw:
            raise ValueError("The entity facet has a name.")
        entity: Dict[str, Any] = {"name": cls._value(raw["name"], "entity name")}
        if "predefinedType" in raw and raw["predefinedType"] is not None:
            entity["predefinedType"] = cls._value(raw["predefinedType"], "predefinedType")
        return entity

    @classmethod
    def _facet(cls, name: str, raw: Any) -> Dict[str, Any]:
        if not isinstance(raw, dict):
            raise ValueError(f"A {name} facet is a JSON object.")
        if name == "partOf":
            if "entity" not in raw:
                raise ValueError("The partOf facet has an entity.")
            facet: Dict[str, Any] = {"entity": cls._entity(raw["entity"])}
            if raw.get("relation"):
                facet["relation"] = str(raw["relation"])
            return facet
        if name == "classification":
            if "system" not in raw:
                raise ValueError("The classification facet has a system.")
            facet = {"system": cls._value(raw["system"], "classification system")}
            if raw.get("value") is not None:
                facet["value"] = cls._value(raw["value"], "classification value")
            return facet
        if name == "attribute":
            if "name" not in raw:
                raise ValueError("The attribute facet has a name.")
            facet = {"name": cls._value(raw["name"], "attribute name")}
            if raw.get("value") is not None:
                facet["value"] = cls._value(raw["value"], "attribute value")
            return facet
        if name == "property":
            if "propertySet" not in raw or "baseName" not in raw:
                raise ValueError("The property facet has a propertySet and a baseName.")
            facet = {
                "propertySet": cls._value(raw["propertySet"], "propertySet"),
                "baseName": cls._value(raw["baseName"], "baseName"),
            }
            if raw.get("value") is not None:
                facet["value"] = cls._value(raw["value"], "property value")
            if raw.get("dataType"):
                facet["dataType"] = str(raw["dataType"])
            if raw.get("uri"):
                facet["uri"] = str(raw["uri"])
            if raw.get("cardinality"):
                facet["cardinality"] = str(raw["cardinality"])
            if raw.get("instructions"):
                facet["instructions"] = str(raw["instructions"])
            return facet
        facet = {}
        if raw.get("value") is not None:
            facet["value"] = cls._value(raw["value"], "material value")
        if raw.get("uri"):
            facet["uri"] = str(raw["uri"])
        if raw.get("cardinality"):
            facet["cardinality"] = str(raw["cardinality"])
        return facet

    @classmethod
    def _value(cls, raw: Any, label: str) -> Any:
        if isinstance(raw, (str, int, float, bool)):
            return str(raw)
        if isinstance(raw, dict) and ("simpleValue" in raw or "restriction" in raw):
            return raw
        raise ValueError(f"The {label} is a string or an IDS value object.")

    @classmethod
    def _entity_from_xml(cls, node: ET.Element, namespace: str) -> Dict[str, Any]:
        name: Optional[ET.Element] = node.find(cls._q(namespace, "name"))
        if name is None:
            raise ValueError("The entity facet has no name.")
        entity: Dict[str, Any] = {"name": cls._value_from_xml(name, namespace)}
        predefined: Optional[ET.Element] = node.find(cls._q(namespace, "predefinedType"))
        if predefined is not None:
            entity["predefinedType"] = cls._value_from_xml(predefined, namespace)
        return entity

    @classmethod
    def _facet_from_xml(cls, name: str, node: ET.Element, namespace: str) -> Dict[str, Any]:
        if name == "partOf":
            entity: Optional[ET.Element] = node.find(cls._q(namespace, "entity"))
            if entity is None:
                raise ValueError("The partOf facet has no entity.")
            facet: Dict[str, Any] = {"entity": cls._entity_from_xml(entity, namespace)}
            if node.get("relation"):
                facet["relation"] = node.get("relation")
            return facet
        if name == "classification":
            system: Optional[ET.Element] = node.find(cls._q(namespace, "system"))
            if system is None:
                raise ValueError("The classification facet has no system.")
            facet = {"system": cls._value_from_xml(system, namespace)}
            value: Optional[ET.Element] = node.find(cls._q(namespace, "value"))
            if value is not None:
                facet["value"] = cls._value_from_xml(value, namespace)
            return facet
        if name == "attribute":
            attr_name: Optional[ET.Element] = node.find(cls._q(namespace, "name"))
            if attr_name is None:
                raise ValueError("The attribute facet has no name.")
            facet = {"name": cls._value_from_xml(attr_name, namespace)}
            value = node.find(cls._q(namespace, "value"))
            if value is not None:
                facet["value"] = cls._value_from_xml(value, namespace)
            return facet
        if name == "property":
            pset: Optional[ET.Element] = node.find(cls._q(namespace, "propertySet"))
            base: Optional[ET.Element] = node.find(cls._q(namespace, "baseName"))
            if pset is None or base is None:
                raise ValueError("The property facet has a propertySet and a baseName.")
            facet = {
                "propertySet": cls._value_from_xml(pset, namespace),
                "baseName": cls._value_from_xml(base, namespace),
            }
            value = node.find(cls._q(namespace, "value"))
            if value is not None:
                facet["value"] = cls._value_from_xml(value, namespace)
            if node.get("dataType"):
                facet["dataType"] = node.get("dataType")
            if node.get("uri"):
                facet["uri"] = node.get("uri")
            if node.get("cardinality"):
                facet["cardinality"] = node.get("cardinality")
            if node.get("instructions"):
                facet["instructions"] = node.get("instructions")
            return facet
        facet = {}
        value = node.find(cls._q(namespace, "value"))
        if value is not None:
            facet["value"] = cls._value_from_xml(value, namespace)
        if node.get("uri"):
            facet["uri"] = node.get("uri")
        if node.get("cardinality"):
            facet["cardinality"] = node.get("cardinality")
        return facet

    @classmethod
    def _value_from_xml(cls, node: ET.Element, namespace: str) -> Any:
        simple: Optional[ET.Element] = node.find(cls._q(namespace, "simpleValue"))
        if simple is not None:
            return simple.text or ""
        restriction: Optional[ET.Element] = node.find(cls._q(XS_NAMESPACE, "restriction"))
        if restriction is None:
            raise ValueError("An IDS value has a simpleValue or a restriction.")
        return {"restriction": cls._restriction_from_xml(restriction)}

    @classmethod
    def _restriction_from_xml(cls, node: ET.Element) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"base": node.get("base")}
        for child in list(node):
            tag: str = child.tag.split("}")[-1]
            payload.setdefault(tag, []).append(child.get("value"))
        return payload

    @classmethod
    def _write_entity(cls, node: ET.Element, entity: Dict[str, Any], namespace: str) -> None:
        cls._write_value(node, "name", entity["name"], namespace)
        if "predefinedType" in entity:
            cls._write_value(node, "predefinedType", entity["predefinedType"], namespace)

    @classmethod
    def _write_facet(cls, name: str, node: ET.Element, item: Dict[str, Any], namespace: str) -> None:
        if name == "partOf":
            if item.get("relation"):
                node.set("relation", str(item["relation"]))
            cls._write_entity(ET.SubElement(node, cls._q(namespace, "entity")), item["entity"], namespace)
            return
        if name == "classification":
            if "value" in item:
                cls._write_value(node, "value", item["value"], namespace)
            cls._write_value(node, "system", item["system"], namespace)
            if item.get("uri"):
                node.set("uri", str(item["uri"]))
            if item.get("cardinality"):
                node.set("cardinality", str(item["cardinality"]))
            if item.get("instructions"):
                node.set("instructions", str(item["instructions"]))
            return
        if name == "attribute":
            cls._write_value(node, "name", item["name"], namespace)
            if "value" in item:
                cls._write_value(node, "value", item["value"], namespace)
            if item.get("cardinality"):
                node.set("cardinality", str(item["cardinality"]))
            if item.get("instructions"):
                node.set("instructions", str(item["instructions"]))
            return
        if name == "property":
            cls._write_value(node, "propertySet", item["propertySet"], namespace)
            cls._write_value(node, "baseName", item["baseName"], namespace)
            if "value" in item:
                cls._write_value(node, "value", item["value"], namespace)
            if item.get("dataType"):
                node.set("dataType", str(item["dataType"]))
            if item.get("uri"):
                node.set("uri", str(item["uri"]))
            if item.get("cardinality"):
                node.set("cardinality", str(item["cardinality"]))
            if item.get("instructions"):
                node.set("instructions", str(item["instructions"]))
            return
        if "value" in item:
            cls._write_value(node, "value", item["value"], namespace)
        if item.get("uri"):
            node.set("uri", str(item["uri"]))
        if item.get("cardinality"):
            node.set("cardinality", str(item["cardinality"]))
        if item.get("instructions"):
            node.set("instructions", str(item["instructions"]))

    @classmethod
    def _write_value(cls, parent: ET.Element, tag: str, value: Any, namespace: str) -> None:
        node: ET.Element = ET.SubElement(parent, cls._q(namespace, tag))
        if isinstance(value, dict) and "restriction" in value:
            restriction: Dict[str, Any] = value["restriction"]
            written: ET.Element = ET.SubElement(node, cls._q(XS_NAMESPACE, "restriction"))
            if restriction.get("base"):
                written.set("base", str(restriction["base"]))
            for key, entries in restriction.items():
                if key == "base":
                    continue
                values: List[Any] = entries if isinstance(entries, list) else [entries]
                for entry in values:
                    child: ET.Element = ET.SubElement(written, cls._q(XS_NAMESPACE, key))
                    if entry is not None:
                        child.set("value", str(entry))
            return
        simple: str
        if isinstance(value, dict) and "simpleValue" in value:
            simple = str(value["simpleValue"])
        else:
            simple = str(value)
        ET.SubElement(node, cls._q(namespace, "simpleValue")).text = simple

    @staticmethod
    def simple_text(value: Any) -> Optional[str]:
        """The simple text of a facet value, or None when it is a restriction."""
        if value is None:
            return None
        if isinstance(value, dict):
            if "simpleValue" in value:
                return str(value["simpleValue"])
            return None
        return str(value)

    @staticmethod
    def _q(namespace: str, tag: str) -> str:
        return f"{{{namespace}}}{tag}"
