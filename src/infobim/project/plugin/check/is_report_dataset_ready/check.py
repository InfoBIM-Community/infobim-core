from pathlib import Path
from typing import Optional

from infobim.project.domain.model.contract import ProjectContract
from ontobdc.container.plugin.check.is_dataset_metadata_ready.check import (
    main as check_dataset_metadata_ready,
)
from ontobdc.container.plugin.check.is_dataset_container_index_ready.check import (
    main as check_dataset_container_index_ready,
)


def report_directory(project_path: Path) -> Path:
    """Where the reports are kept: payload/document of the report dataset."""
    return project_path.joinpath(
        ProjectContract.REPORT_DATASET_NAME,
        ProjectContract.PAYLOAD_DIRECTORY_NAME,
        ProjectContract.DOCUMENT_DIRECTORY_NAME,
    )


def main(project_path: Optional[str] = None, root_path: Optional[str] = None) -> int:
    if not isinstance(project_path, str) or not project_path.strip():
        return 1
    if not isinstance(root_path, str) or not root_path.strip():
        return 1

    project: Path = Path(project_path).expanduser().resolve()
    dataset_path: Path = project / ProjectContract.REPORT_DATASET_NAME
    if not dataset_path.is_dir() or not report_directory(project).is_dir():
        return 1

    if check_dataset_metadata_ready(dataset_path=str(dataset_path), root_path=root_path) != 0:
        return 1

    return check_dataset_container_index_ready(dataset_path=str(dataset_path), root_path=root_path)


if __name__ == "__main__":
    raise SystemExit(main())
