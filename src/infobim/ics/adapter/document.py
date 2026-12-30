"""Read, write and validate an Information Color Specification (.icsx)."""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.etree import ElementTree as ET

from infobim.specification.adapter.facets import ICS_NAMESPACE, IFC_VERSIONS, FacetDocument
from infobim.specification.adapter.runtime import xmlschema

COLOR_PATTERN: re.Pattern[str] = re.compile(r"^#[0-9A-Fa-f]{6}$")
SCHEMA_PATH: Path = Path(__file__).resolve().parents[1] / "schema" / "ics.xsd"


class IcsDocument:
    """An ICS file as JSON the rule editor can save and load."""

    @classmethod
    def schema(cls) -> Any:
        return xmlschema().XMLSchema(str(SCHEMA_PATH))

    @classmethod
    def validate_file(cls, path: Path) -> Dict[str, Any]:
        """
        Validate ``path`` against the ICS XSD and the style rules.

        Raises:
            FileNotFoundError: the path is not a file.
            ValueError: the file is not a valid ICS document.
        """
        if not path.is_file():
            raise FileNotFoundError(f"{path} is not an ICS file.")
        schema = cls.schema()
        try:
            schema.validate(str(path))
        except Exception as error:
            raise ValueError(f"The ICS file {path.name} is not valid: {error}") from error
        document: Dict[str, Any] = cls.read(path)
        cls._check_styles(document)
        return document

    @classmethod
    def read(cls, path: Path) -> Dict[str, Any]:
        """The ICS document as JSON."""
        if not path.is_file():
            raise FileNotFoundError(f"{path} is not an ICS file.")
        tree: ET.ElementTree = ET.parse(path)
        root: ET.Element = tree.getroot()
        if root.tag != f"{{{ICS_NAMESPACE}}}ics":
            raise ValueError(f"The file {path.name} is not an ICS document.")
        info_node: Optional[ET.Element] = root.find(f"{{{ICS_NAMESPACE}}}info")
        if info_node is None:
            raise ValueError(f"The ICS file {path.name} has no info.")
        info: Dict[str, str] = {}
        for child in list(info_node):
            info[child.tag.split('}')[-1]] = child.text or ""
        rules_node: Optional[ET.Element] = root.find(f"{{{ICS_NAMESPACE}}}rules")
        if rules_node is None:
            raise ValueError(f"The ICS file {path.name} has no rules.")
        rules: List[Dict[str, Any]] = []
        for index, rule_node in enumerate(rules_node.findall(f"{{{ICS_NAMESPACE}}}rule")):
            rules.append(cls._rule_from_xml(rule_node, index))
        return {
            "format": "ics",
            "version": root.get("version") or "1.0",
            "info": info,
            "title": info.get("title", ""),
            "rules": rules,
        }

    @classmethod
    def write(cls, path: Path, document: Dict[str, Any]) -> Dict[str, Any]:
        """Write ``document`` as ICS XML and validate the file."""
        normalized: Dict[str, Any] = cls.normalize(document)
        ET.register_namespace("", ICS_NAMESPACE)
        ET.register_namespace("xs", "http://www.w3.org/2001/XMLSchema")
        root: ET.Element = ET.Element(f"{{{ICS_NAMESPACE}}}ics")
        root.set("version", str(normalized.get("version") or "1.0"))
        info_node: ET.Element = ET.SubElement(root, f"{{{ICS_NAMESPACE}}}info")
        info: Dict[str, Any] = normalized["info"]
        for key in ("title", "copyright", "version", "description", "author", "date", "purpose", "milestone"):
            if key in info and info[key] not in (None, ""):
                ET.SubElement(info_node, f"{{{ICS_NAMESPACE}}}{key}").text = str(info[key])
        rules_node: ET.Element = ET.SubElement(root, f"{{{ICS_NAMESPACE}}}rules")
        for rule in normalized["rules"]:
            rule_node: ET.Element = ET.SubElement(rules_node, f"{{{ICS_NAMESPACE}}}rule")
            rule_node.set("name", rule["name"])
            rule_node.set("ifcVersion", " ".join(rule["ifcVersion"]))
            if rule.get("identifier"):
                rule_node.set("identifier", str(rule["identifier"]))
            if rule.get("description"):
                rule_node.set("description", str(rule["description"]))
            if rule.get("instructions"):
                rule_node.set("instructions", str(rule["instructions"]))
            applicability_node: ET.Element = ET.SubElement(rule_node, f"{{{ICS_NAMESPACE}}}applicability")
            FacetDocument.write_applicability(applicability_node, rule["applicability"], ICS_NAMESPACE)
            style: Optional[Dict[str, Any]] = rule.get("style")
            if style:
                style_node: ET.Element = ET.SubElement(rule_node, f"{{{ICS_NAMESPACE}}}style")
                if style.get("color"):
                    style_node.set("color", str(style["color"]))
                if style.get("transparency") is not None:
                    style_node.set("transparency", str(style["transparency"]))
        path.parent.mkdir(parents=True, exist_ok=True)
        tree: ET.ElementTree = ET.ElementTree(root)
        ET.indent(tree, space="  ")
        tree.write(path, encoding="utf-8", xml_declaration=True)
        return cls.validate_file(path)

    @classmethod
    def normalize(cls, raw: Any) -> Dict[str, Any]:
        """
        The document the writer accepts.

        Raises:
            ValueError: the document is missing a title or a rule, or a style is wrong.
        """
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except json.JSONDecodeError as error:
                raise ValueError(f"The ICS document is not JSON: {error}") from error
        if not isinstance(raw, dict):
            raise ValueError("The ICS document is a JSON object.")
        info: Dict[str, Any] = dict(raw.get("info") or {})
        title: str = str(raw.get("title") or info.get("title") or "").strip()
        if not title:
            raise ValueError("The ICS document has a title.")
        info["title"] = title
        rules_raw: Any = raw.get("rules")
        if not isinstance(rules_raw, list) or not rules_raw:
            raise ValueError("The ICS document has at least one rule.")
        rules: List[Dict[str, Any]] = [cls._normalize_rule(item, index) for index, item in enumerate(rules_raw)]
        document: Dict[str, Any] = {
            "format": "ics",
            "version": str(raw.get("version") or "1.0"),
            "info": info,
            "title": title,
            "rules": rules,
        }
        cls._check_styles(document)
        return document

    @classmethod
    def _normalize_rule(cls, raw: Any, index: int) -> Dict[str, Any]:
        if not isinstance(raw, dict):
            raise ValueError(f"Rule {index + 1} is a JSON object.")
        name: str = str(raw.get("name") or "").strip()
        if not name:
            raise ValueError(f"Rule {index + 1} has a name.")
        versions: Any = raw.get("ifcVersion") or list(IFC_VERSIONS)
        if isinstance(versions, str):
            versions = versions.split()
        if not isinstance(versions, list) or not versions:
            raise ValueError(f"Rule {name} has an ifcVersion.")
        for version in versions:
            if version not in IFC_VERSIONS:
                raise ValueError(f"Rule {name} names an unknown IFC version {version}.")
        applicability: Dict[str, Any] = FacetDocument.normalize_applicability(raw.get("applicability"))
        if not applicability:
            raise ValueError(f"Rule {name} has applicability facets.")
        rule: Dict[str, Any] = {
            "name": name,
            "ifcVersion": [str(version) for version in versions],
            "applicability": applicability,
        }
        if raw.get("identifier"):
            rule["identifier"] = str(raw["identifier"])
        if raw.get("description"):
            rule["description"] = str(raw["description"])
        if raw.get("instructions"):
            rule["instructions"] = str(raw["instructions"])
        if raw.get("style") is not None:
            rule["style"] = cls._normalize_style(raw["style"], name)
        return rule

    @classmethod
    def _normalize_style(cls, raw: Any, rule_name: str) -> Dict[str, Any]:
        if not isinstance(raw, dict):
            raise ValueError(f"The style of rule {rule_name} is a JSON object.")
        style: Dict[str, Any] = {}
        if raw.get("color") not in (None, ""):
            color: str = str(raw["color"])
            if not COLOR_PATTERN.fullmatch(color):
                raise ValueError(f"The color of rule {rule_name} is an RGB hex such as #D32F2F.")
            style["color"] = color.upper()
        if raw.get("transparency") is not None and raw.get("transparency") != "":
            try:
                transparency: float = float(raw["transparency"])
            except (TypeError, ValueError) as error:
                raise ValueError(f"The transparency of rule {rule_name} is a number from 0 to 1.") from error
            if transparency < 0 or transparency > 1:
                raise ValueError(f"The transparency of rule {rule_name} is a number from 0 to 1.")
            style["transparency"] = transparency
        return style

    @classmethod
    def _check_styles(cls, document: Dict[str, Any]) -> None:
        for rule in document["rules"]:
            if rule.get("style") is not None:
                cls._normalize_style(rule["style"], rule["name"])

    @classmethod
    def _rule_from_xml(cls, node: ET.Element, index: int) -> Dict[str, Any]:
        name: str = node.get("name") or ""
        if not name:
            raise ValueError(f"Rule {index + 1} has no name.")
        versions: List[str] = (node.get("ifcVersion") or "").split()
        applicability_node: Optional[ET.Element] = node.find(f"{{{ICS_NAMESPACE}}}applicability")
        rule: Dict[str, Any] = {
            "index": index,
            "name": name,
            "ifcVersion": versions,
            "applicability": FacetDocument.applicability_from_xml(applicability_node, ICS_NAMESPACE),
        }
        if node.get("identifier"):
            rule["identifier"] = node.get("identifier")
        if node.get("description"):
            rule["description"] = node.get("description")
        if node.get("instructions"):
            rule["instructions"] = node.get("instructions")
        style_node: Optional[ET.Element] = node.find(f"{{{ICS_NAMESPACE}}}style")
        if style_node is not None:
            style: Dict[str, Any] = {}
            if style_node.get("color"):
                style["color"] = style_node.get("color")
            if style_node.get("transparency") is not None:
                style["transparency"] = float(style_node.get("transparency") or "0")
            rule["style"] = style
        return rule
