from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from infobim.project.plugin.check.is_report_dataset_ready.check import (
    main as check_report_dataset_ready,
    report_directory,
)
from infobim.project.plugin.check.is_report_dataset_ready.hotfix import (
    main as create_report_dataset,
)


class IfcHealthReport:
    """The report of the health of an IFC model, in markdown, kept in the report dataset of the project."""

    @classmethod
    def markdown(cls, scope: str, results: List[Dict[str, Any]]) -> str:
        failed: List[Dict[str, Any]] = [result for result in results if not result["passed"]]
        lines: List[str] = [
            f"# IFC health: {scope}",
            "",
            f"Generated at {datetime.now().replace(microsecond=0).isoformat()}.",
            "",
            (
                f"Every one of the {len(results)} verifications holds."
                if not failed
                else f"{len(failed)} of {len(results)} verifications did not hold."
            ),
            "",
        ]
        result: Dict[str, Any]
        for result in results:
            lines.append(f"## {'✓' if result['passed'] else '✕'} {result['label']}")
            lines.append("")
            detail: str
            for detail in result["details"]:
                lines.extend(["```text", detail.rstrip(), "```", ""])
            if result["passed"]:
                lines.append("Holds.")
                lines.append("")
        return "\n".join(lines)

    @classmethod
    def file_name(cls, scope: str) -> str:
        return f"{scope.replace('/', '__')}.md"

    @classmethod
    def write(cls, project_path: Path, root_path: Path, scope: str, results: List[Dict[str, Any]]) -> Path:
        """
        Write the report of the model to payload/document of the report dataset, creating the dataset when the project has none.

        Raises:
            RuntimeError: the report dataset could not be created.
        """
        if check_report_dataset_ready(project_path=str(project_path), root_path=str(root_path)) != 0:
            if create_report_dataset(project_path=str(project_path), root_path=str(root_path)) != 0:
                raise RuntimeError(f"The report dataset of the project at {project_path} could not be created.")

        path: Path = report_directory(project_path) / cls.file_name(scope)
        path.write_text(cls.markdown(scope, results), encoding="utf-8")
        return path
