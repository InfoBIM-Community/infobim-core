"""Apply an ICS document to IFC models."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from infobim.ics.adapter.document import IcsDocument
from infobim.specification.adapter.matching import ApplicabilityMatcher
from infobim.specification.adapter.record import ElementRecord
from infobim.specification.adapter.scope import EvaluationScope


class IcsEvaluation:
    """Matched elements, resolved styles, hidden GlobalIds and the legend."""

    FAIL_COLOR: str = "#D32F2F"

    @classmethod
    def evaluate(cls, project_path: Path, ics_path: Path, federated: bool, model_path: Optional[str]) -> Dict[str, Any]:
        document: Dict[str, Any] = IcsDocument.validate_file(ics_path)
        scope: Dict[str, Any] = EvaluationScope.resolve(project_path, federated, model_path)
        opened = EvaluationScope.open_models(scope["models"])
        allowed: Optional[Set[str]] = scope["global_ids"]
        rules_out: List[Dict[str, Any]] = []
        claimed: Dict[str, Dict[str, Any]] = {}
        universe: Dict[str, Dict[str, Any]] = {}
        for model_file, model in opened:
            relative: str = EvaluationScope._relative(project_path, model_file)
            for element in cls._universe(model, allowed):
                record: Dict[str, Any] = ElementRecord.of(element, relative)
                universe[record["global_id"]] = record
        for index, rule in enumerate(document["rules"]):
            matched_rows: List[Dict[str, Any]] = []
            seen: Set[str] = set()
            for model_file, model in opened:
                relative = EvaluationScope._relative(project_path, model_file)
                for element in ApplicabilityMatcher.match(model, rule["applicability"], rule["ifcVersion"], allowed):
                    row: Dict[str, Any] = ElementRecord.of(element, relative, rule["applicability"])
                    if row["global_id"] in seen:
                        continue
                    seen.add(row["global_id"])
                    matched_rows.append(row)
                    if row["global_id"] not in claimed:
                        style: Dict[str, Any] = dict(rule.get("style") or {})
                        claimed[row["global_id"]] = {
                            **row,
                            "visible": True,
                            "rule_index": index,
                            "rule_name": rule["name"],
                            "rule_identifier": rule.get("identifier"),
                            "color": style.get("color"),
                            "transparency": style.get("transparency"),
                        }
            rules_out.append(
                {
                    "index": index,
                    "identifier": rule.get("identifier"),
                    "name": rule["name"],
                    "style": rule.get("style"),
                    "applicability": rule["applicability"],
                    "matched_count": len(matched_rows),
                    "elements": matched_rows,
                }
            )
        visible: List[Dict[str, Any]] = list(claimed.values())
        hidden: List[str] = sorted(global_id for global_id in universe if global_id not in claimed)
        legend: List[Dict[str, Any]] = [
            {
                "rule_index": rule["index"],
                "identifier": rule["identifier"],
                "name": rule["name"],
                "color": (rule.get("style") or {}).get("color"),
                "transparency": (rule.get("style") or {}).get("transparency"),
                "count": rule["matched_count"],
            }
            for rule in rules_out
        ]
        try:
            relative_ics: str = ics_path.resolve().relative_to(project_path.resolve()).as_posix()
        except ValueError:
            relative_ics = str(ics_path)
        return {
            "format": "ics",
            "version": document["version"],
            "path": relative_ics,
            "title": document["title"],
            "scope": scope["kind"],
            "models": scope["relative"],
            "precedence": "first-rule-wins",
            "visibility": "matched-only",
            "canvas": {
                "start": "empty",
                "show": "matched",
                "elements": visible,
            },
            "rules": rules_out,
            "elements": visible,
            "hidden_global_ids": hidden,
            "legend": legend,
        }

    @staticmethod
    def _universe(model: Any, allowed: Optional[Set[str]]) -> List[Any]:
        elements: List[Any] = list(model.by_type("IfcElement"))
        if allowed is None:
            return elements
        return [element for element in elements if str(element.GlobalId) in allowed]
