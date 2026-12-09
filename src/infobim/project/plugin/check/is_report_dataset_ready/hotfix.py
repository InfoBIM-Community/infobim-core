from pathlib import Path
from typing import Optional

from infobim.project.domain.model.contract import ProjectContract
from infobim.project.plugin.check.is_report_dataset_ready.check import (
    main as check_report_dataset_ready,
    report_directory,
)
from ontobdc.container.adapter.dataset import DatasetTitleRepository
from ontobdc.container.plugin.check.is_dataset_container_index_ready.hotfix import (
    main as index_dataset_in_container,
)
from ontobdc.container.plugin.check.is_dataset_metadata_ready.hotfix import (
    main as create_dataset_metadata,
)


def main(project_path: Optional[str] = None, root_path: Optional[str] = None) -> int:
    """
    Create the report dataset of the project, with its metadata, its title and its entry in the container, and the directory
    payload/document the reports are written to.

    The container's own metadata is the project's, which must already be in place: a path that is not a project is not repaired.
    """
    if not isinstance(project_path, str) or not project_path.strip():
        return 1
    if not isinstance(root_path, str) or not root_path.strip():
        return 1

    project: Path = Path(project_path).expanduser().resolve()
    if not project.joinpath(ProjectContract.DATASET_NAME).is_dir():
        return 1

    dataset_path: Path = project / ProjectContract.REPORT_DATASET_NAME
    report_directory(project).mkdir(parents=True, exist_ok=True)

    if create_dataset_metadata(dataset_path=str(dataset_path), root_path=root_path) != 0:
        return 1

    DatasetTitleRepository(dataset_path).write_title(ProjectContract.REPORT_DATASET_TITLE)

    if index_dataset_in_container(dataset_path=str(dataset_path), root_path=root_path) != 0:
        return 1

    return check_report_dataset_ready(project_path=str(project), root_path=root_path)


if __name__ == "__main__":
    raise SystemExit(main())
