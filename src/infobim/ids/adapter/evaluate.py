"""Evaluate an IDS file: applicability, pass, fail, and what is missing."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from infobim.ids.adapter.document import IdsDocument
from infobim.specification.adapter.record import ElementRecord
from infobim.specification.adapter.runtime import ifctester_ids
from infobim.specification.adapter.scope import EvaluationScope


class IdsEvaluation:
    """Per specification, the elements applicability catches and which fail requirements."""

    FAIL_COLOR: str = "#D32F2F"

    @classmethod
    def evaluate(cls, project_path: Path, ids_path: Path, federated: bool, model_path: Optional[str]) -> Dict[str, Any]:
        document: Dict[str, Any] = IdsDocument.validate_file(ids_path)
        scope: Dict[str, Any] = EvaluationScope.resolve(project_path, federated, model_path)
        opened = EvaluationScope.open_models(scope["models"])
        allowed: Optional[Set[str]] = scope["global_ids"]
        loaded: Any = ifctester_ids().open(str(ids_path), validate=True)
        specifications_out: List[Dict[str, Any]] = []
        canvas_by_id: Dict[str, Dict[str, Any]] = {}
        universe: Dict[str, Dict[str, Any]] = {}
        for model_file, model in opened:
            relative: str = EvaluationScope._relative(project_path, model_file)
            for element in model.by_type("IfcElement"):
                if allowed is not None and str(element.GlobalId) not in allowed:
                    continue
                record: Dict[str, Any] = ElementRecord.of(element, relative)
                universe[record["global_id"]] = record
        for index, specification in enumerate(loaded.specifications):
            rows: List[Dict[str, Any]] = []
            seen: Set[str] = set()
            source: Dict[str, Any] = document["specifications"][index]
            for model_file, model in opened:
                relative = EvaluationScope._relative(project_path, model_file)
                specification.reset_status()
                specification.check_ifc_version(model)
                specification.validate(model)
                failed_ids: Set[str] = {str(element.GlobalId) for element in specification.failed_entities}
                missing_by_id: Dict[str, List[str]] = cls._missing(specification)
                for element in specification.applicable_entities:
                    global_id: str = str(element.GlobalId)
                    if allowed is not None and global_id not in allowed:
                        continue
                    if global_id in seen:
                        continue
                    seen.add(global_id)
                    row: Dict[str, Any] = ElementRecord.of(element, relative, source["applicability"])
                    passed: bool = global_id not in failed_ids
                    missing: List[str] = missing_by_id.get(global_id, [])
                    row["passed"] = passed
                    row["missing"] = missing
                    rows.append(row)
                    current: Optional[Dict[str, Any]] = canvas_by_id.get(global_id)
                    failed_now: bool = not passed
                    if current is None or (failed_now and not current.get("failed")):
                        canvas_by_id[global_id] = {
                            **row,
                            "visible": True,
                            "failed": failed_now,
                            "color": cls.FAIL_COLOR if failed_now else None,
                            "specification_index": index,
                            "specification_name": specification.name,
                        }
            passed_count: int = sum(1 for row in rows if row["passed"])
            failed_count: int = len(rows) - passed_count
            specifications_out.append(
                {
                    "index": index,
                    "identifier": source.get("identifier"),
                    "name": specification.name,
                    "applicability": source["applicability"],
                    "requirements": source["requirements"],
                    "matched_count": len(rows),
                    "passed_count": passed_count,
                    "failed_count": failed_count,
                    "elements": rows,
                }
            )
        visible: List[Dict[str, Any]] = list(canvas_by_id.values())
        hidden: List[str] = sorted(global_id for global_id in universe if global_id not in canvas_by_id)
        try:
            relative_ids: str = ids_path.resolve().relative_to(project_path.resolve()).as_posix()
        except ValueError:
            relative_ids = str(ids_path)
        return {
            "format": "ids",
            "path": relative_ids,
            "title": document["title"],
            "scope": scope["kind"],
            "models": scope["relative"],
            "visibility": "matched-only",
            "canvas": {
                "start": "empty",
                "show": "applicable",
                "fail_color": cls.FAIL_COLOR,
                "elements": visible,
            },
            "specifications": specifications_out,
            "elements": visible,
            "hidden_global_ids": hidden,
        }

    @staticmethod
    def _missing(specification: Any) -> Dict[str, List[str]]:
        missing: Dict[str, List[str]] = {}
        for facet in specification.requirements:
            for failure in facet.failures:
                element: Any = failure["element"]
                reason: str = str(failure["reason"])
                missing.setdefault(str(element.GlobalId), []).append(reason)
        return missing
