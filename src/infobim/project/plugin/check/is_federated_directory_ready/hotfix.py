from pathlib import Path
from typing import Optional

from infobim.project.domain.model.contract import ProjectContract
from infobim.project.plugin.check.is_federated_directory_ready.check import (
    federated_directory,
    main as check_federated_directory_ready,
)


def main(project_path: Optional[str] = None) -> int:
    if not isinstance(project_path, str) or not project_path.strip():
        return 1

    project: Path = Path(project_path).expanduser().resolve()
    # The reserved dataset is the project's own: a project that has none is not one, and is not repaired here.
    if not project.joinpath(ProjectContract.DATASET_NAME).is_dir():
        return 1

    federated_directory(project).mkdir(parents=True, exist_ok=True)

    return check_federated_directory_ready(project_path=str(project))


if __name__ == "__main__":
    raise SystemExit(main())
