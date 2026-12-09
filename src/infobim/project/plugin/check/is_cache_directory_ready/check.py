from pathlib import Path
from typing import Optional

from infobim.project.domain.model.contract import ProjectContract


def cache_directory(project_path: Path) -> Path:
    """Where what is built from the federation is kept so that it is not built again: cache, in the root of the reserved dataset."""
    return project_path.joinpath(ProjectContract.DATASET_NAME, ProjectContract.CACHE_DIRECTORY_NAME)


def main(project_path: Optional[str] = None) -> int:
    if not isinstance(project_path, str) or not project_path.strip():
        return 1

    return 0 if cache_directory(Path(project_path).expanduser().resolve()).is_dir() else 1


if __name__ == "__main__":
    raise SystemExit(main())
