from pathlib import Path
from typing import List, Optional

from infobim.project.adapter.units import ProjectUnits, UnitKey
from infobim.project.plugin.check.is_project_units_declared.check import main as check_project_units_declared


def copy(project_path: str, ifc_model_path: str) -> List[UnitKey]:
    """Copy into the IfcProject the units of the types it has none of; returns the types copied."""
    return ProjectUnits.copy_missing(Path(project_path).expanduser().resolve(), Path(ifc_model_path).expanduser().resolve())


def main(project_path: Optional[str] = None, ifc_model_path: Optional[str] = None) -> int:
    if not isinstance(project_path, str) or not project_path.strip() or not isinstance(ifc_model_path, str) or not ifc_model_path.strip():
        return 1

    copy(project_path, ifc_model_path)

    return check_project_units_declared(project_path=project_path, ifc_model_path=ifc_model_path)


if __name__ == "__main__":
    raise SystemExit(main())
