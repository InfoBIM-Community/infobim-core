from pathlib import Path
from typing import Optional

from infobim.project.domain.model.contract import ProjectContract


def federated_directory(project_path: Path) -> Path:
    """Where the federation keeps what it produces: payload/federated of the reserved dataset."""
    return project_path.joinpath(
        ProjectContract.DATASET_NAME,
        ProjectContract.PAYLOAD_DIRECTORY_NAME,
        ProjectContract.FEDERATED_DIRECTORY_NAME,
    )


def main(project_path: Optional[str] = None) -> int:
    if not isinstance(project_path, str) or not project_path.strip():
        return 1

    return 0 if federated_directory(Path(project_path).expanduser().resolve()).is_dir() else 1


if __name__ == "__main__":
    raise SystemExit(main())
