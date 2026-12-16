from pathlib import Path
from typing import Sequence

from infobim.project.domain.model.contract import ProjectContract


class SpreadsheetArguments:
    """What the commands of the federated workbooks share: how their arguments are matched and which file a path names."""

    SELECTOR_FLAG = "--global-id"
    PATH_FLAG = "--spreadsheet-path"
    PATH_KEY = "spreadsheet_path"
    SUFFIX = ".xlsx"

    @classmethod
    def matches(cls, scoped_args: Sequence[str], action: str, required: Sequence[str], optional: Sequence[str] = ()) -> bool:
        """
        Whether the scoped args are the action flag, alone, and the flags with a value: each of ``required`` once, and each
        of ``optional`` once at most, besides ``--global-id``, which selects the project, in any order.
        """
        remaining = list(scoped_args)
        if remaining.count(action) != 1:
            return False
        remaining.remove(action)
        if len(remaining) % 2 != 0:
            return False
        flags = remaining[0::2]
        values = remaining[1::2]
        if len(set(flags)) != len(flags) or any(flag not in (*required, *optional, cls.SELECTOR_FLAG) for flag in flags):
            return False
        if any(flag not in flags for flag in required):
            return False

        return all(value.strip() and not value.startswith("--") for value in values)

    @classmethod
    def workbook(cls, project_path: Path, text: str) -> str:
        """
        The path of the workbook the text names, from the root of the project, with ``/``.

        Raises:
            ValueError: the path is not of an .xlsx file inside the project and outside its reserved dataset.
            FileNotFoundError: the file is not in the project.
        """
        file: Path = Path(text).expanduser()
        file = (file if file.is_absolute() else project_path / file).resolve()
        try:
            relative: Path = file.relative_to(project_path.resolve())
        except ValueError as error:
            raise ValueError(f"The workbook {text} is not inside the project.") from error
        if relative.parts[0] == ProjectContract.DATASET_NAME or any(part.startswith(".") for part in relative.parts):
            raise ValueError(f"The workbook {text} is in a hidden folder of the project, and only the files of the person are federated.")
        if file.suffix.lower() != cls.SUFFIX:
            raise ValueError(f"The file {text} is not an Excel workbook ({cls.SUFFIX}).")
        if not file.is_file():
            raise FileNotFoundError(f"The workbook {text} is not in the project.")

        return relative.as_posix()
