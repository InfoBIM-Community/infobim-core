from pathlib import Path
from typing import Optional

from infobim.project.adapter.units import ProjectUnits


def main(project_path: Optional[str] = None, ifc_model_path: Optional[str] = None) -> int:
    """
    Whether the IfcProject of the project declares a unit of every type the IFC model does. An error the files give
    (a descriptor that is not there, a model that cannot be read) is raised, not answered as a verdict.
    """
    if not isinstance(project_path, str) or not project_path.strip() or not isinstance(ifc_model_path, str) or not ifc_model_path.strip():
        return 1

    missing = ProjectUnits.missing(Path(project_path).expanduser().resolve(), Path(ifc_model_path).expanduser().resolve())

    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
