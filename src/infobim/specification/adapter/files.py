"""Specification files of a project container."""

from pathlib import Path
from typing import Dict, List


class SpecificationFiles:
    """Find ``.icsx`` or ``.ids`` files in a project, skipping hidden folders."""

    @classmethod
    def list(cls, project_path: Path, suffix: str) -> List[Dict[str, str]]:
        """Each file, by path relative to the project, sorted."""
        found: List[Dict[str, str]] = []
        for path in sorted(project_path.rglob(f"*{suffix}")):
            if not path.is_file():
                continue
            relative: Path = path.relative_to(project_path)
            if any(part.startswith(".") for part in relative.parts):
                continue
            found.append({"path": relative.as_posix(), "name": path.name})
        return found

    @classmethod
    def resolve(cls, project_path: Path, requested: str) -> Path:
        """
        The file named by ``requested``, in the project or as given.

        Raises:
            FileNotFoundError: the path is not a file.
        """
        for candidate in (Path(requested).expanduser(), project_path / requested):
            if candidate.is_file():
                return candidate.resolve()
        target: Path = Path(requested).expanduser()
        if not target.is_absolute():
            target = project_path / requested
        return target.resolve()
