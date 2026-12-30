"""Read, write and validate a buildingSMART IDS file."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.etree import ElementTree as ET

from infobim.specification.adapter.facets import IDS_NAMESPACE, IFC_VERSIONS, FacetDocument
from infobim.specification.adapter.runtime import ifctester_ids


class IdsDocument:
    """An IDS file as JSON the shared rule editor can save and load."""

    @classmethod
    def validate_file(cls, path: Path) -> Dict[str, Any]:
        """
        Validate ``path`` against the IDS 1.0 schema.

        Raises:
            FileNotFoundError: the path is not a file.
            ValueError: the file is not a valid IDS document.
        """
        if not path.is_file():
            raise FileNotFoundError(f"{path} is not an IDS file.")
        try:
            ifctester_ids().open(str(path), validate=True)
        except Exception as error:
            raise ValueError(f"The IDS file {path.name} is not valid: {error}") from error
        return cls.read(path)

    @classmethod
    def read(cls, path: Path) -> Dict[str, Any]:
        if not path.is_file():
            raise FileNotFoundError(f"{path} is not an IDS file.")
        tree: ET.ElementTree = ET.parse(path)
        root: ET.Element = tree.getroot()
        if root.tag != f"{{{IDS_NAMESPACE}}}ids":
            raise ValueError(f"The file {path.name} is not an IDS document.")
        info_node: Optional[ET.Element] = root.find(f"{{{IDS_NAMESPACE}}}info")
        if info_node is None:
            raise ValueError(f"The IDS file {path.name} has no info.")
        info: Dict[str, str] = {}
        for child in list(info_node):
            info[child.tag.split("}")[-1]] = child.text or ""
        specifications_node: Optional[ET.Element] = root.find(f"{{{IDS_NAMESPACE}}}specifications")
        if specifications_node is None:
            raise ValueError(f"The IDS file {path.name} has no specifications.")
        specifications: List[Dict[str, Any]] = []
        for index, node in enumerate(specifications_node.findall(f"{{{IDS_NAMESPACE}}}specification")):
            specifications.append(cls._specification_from_xml(node, index))
        return {
            "format": "ids",
            "info": info,
            "title": info.get("title", ""),
            "specifications": specifications,
        }

    @classmethod
    def write(cls, path: Path, document: Dict[str, Any]) -> Dict[str, Any]:
        normalized: Dict[str, Any] = cls.normalize(document)
        ET.register_namespace("", IDS_NAMESPACE)
        ET.register_namespace("xs", "http://www.w3.org/2001/XMLSchema")
        root: ET.Element = ET.Element(f"{{{IDS_NAMESPACE}}}ids")
        info_node: ET.Element = ET.SubElement(root, f"{{{IDS_NAMESPACE}}}info")
        info: Dict[str, Any] = normalized["info"]
        for key in ("title", "copyright", "version", "description", "author", "date", "purpose", "milestone"):
            if key in info and info[key] not in (None, ""):
                ET.SubElement(info_node, f"{{{IDS_NAMESPACE}}}{key}").text = str(info[key])
        specifications_node: ET.Element = ET.SubElement(root, f"{{{IDS_NAMESPACE}}}specifications")
        for specification in normalized["specifications"]:
            node: ET.Element = ET.SubElement(specifications_node, f"{{{IDS_NAMESPACE}}}specification")
            node.set("name", specification["name"])
            node.set("ifcVersion", " ".join(specification["ifcVersion"]))
            if specification.get("identifier"):
                node.set("identifier", str(specification["identifier"]))
            if specification.get("description"):
                node.set("description", str(specification["description"]))
            if specification.get("instructions"):
                node.set("instructions", str(specification["instructions"]))
            applicability_node: ET.Element = ET.SubElement(node, f"{{{IDS_NAMESPACE}}}applicability")
            FacetDocument.write_applicability(applicability_node, specification["applicability"], IDS_NAMESPACE)
            requirements: Dict[str, Any] = specification.get("requirements") or {}
            requirements_node: ET.Element = ET.SubElement(node, f"{{{IDS_NAMESPACE}}}requirements")
            FacetDocument.write_applicability(requirements_node, requirements, IDS_NAMESPACE)
        path.parent.mkdir(parents=True, exist_ok=True)
        tree: ET.ElementTree = ET.ElementTree(root)
        ET.indent(tree, space="  ")
        tree.write(path, encoding="utf-8", xml_declaration=True)
        return cls.validate_file(path)

    @classmethod
    def normalize(cls, raw: Any) -> Dict[str, Any]:
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except json.JSONDecodeError as error:
                raise ValueError(f"The IDS document is not JSON: {error}") from error
        if not isinstance(raw, dict):
            raise ValueError("The IDS document is a JSON object.")
        info: Dict[str, Any] = dict(raw.get("info") or {})
        title: str = str(raw.get("title") or info.get("title") or "").strip()
        if not title:
            raise ValueError("The IDS document has a title.")
        info["title"] = title
        specifications_raw: Any = raw.get("specifications")
        if not isinstance(specifications_raw, list) or not specifications_raw:
            raise ValueError("The IDS document has at least one specification.")
        specifications: List[Dict[str, Any]] = [
            cls._normalize_specification(item, index) for index, item in enumerate(specifications_raw)
        ]
        return {"format": "ids", "info": info, "title": title, "specifications": specifications}

    @classmethod
    def _normalize_specification(cls, raw: Any, index: int) -> Dict[str, Any]:
        if not isinstance(raw, dict):
            raise ValueError(f"Specification {index + 1} is a JSON object.")
        name: str = str(raw.get("name") or "").strip()
        if not name:
            raise ValueError(f"Specification {index + 1} has a name.")
        versions: Any = raw.get("ifcVersion") or list(IFC_VERSIONS)
        if isinstance(versions, str):
            versions = versions.split()
        if not isinstance(versions, list) or not versions:
            raise ValueError(f"Specification {name} has an ifcVersion.")
        for version in versions:
            if version not in IFC_VERSIONS:
                raise ValueError(f"Specification {name} names an unknown IFC version {version}.")
        applicability: Dict[str, Any] = FacetDocument.normalize_applicability(raw.get("applicability"))
        if not applicability:
            raise ValueError(f"Specification {name} has applicability facets.")
        requirements: Dict[str, Any] = FacetDocument.normalize_applicability(raw.get("requirements") or {})
        specification: Dict[str, Any] = {
            "name": name,
            "ifcVersion": [str(version) for version in versions],
            "applicability": applicability,
            "requirements": requirements,
        }
        if raw.get("identifier"):
            specification["identifier"] = str(raw["identifier"])
        if raw.get("description"):
            specification["description"] = str(raw["description"])
        if raw.get("instructions"):
            specification["instructions"] = str(raw["instructions"])
        return specification

    @classmethod
    def _specification_from_xml(cls, node: ET.Element, index: int) -> Dict[str, Any]:
        name: str = node.get("name") or ""
        if not name:
            raise ValueError(f"Specification {index + 1} has no name.")
        specification: Dict[str, Any] = {
            "index": index,
            "name": name,
            "ifcVersion": (node.get("ifcVersion") or "").split(),
            "applicability": FacetDocument.applicability_from_xml(
                node.find(f"{{{IDS_NAMESPACE}}}applicability"), IDS_NAMESPACE
            ),
            "requirements": FacetDocument.applicability_from_xml(
                node.find(f"{{{IDS_NAMESPACE}}}requirements"), IDS_NAMESPACE
            ),
        }
        if node.get("identifier"):
            specification["identifier"] = node.get("identifier")
        if node.get("description"):
            specification["description"] = node.get("description")
        if node.get("instructions"):
            specification["instructions"] = node.get("instructions")
        return specification
