from pathlib import Path
from typing import List

from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.project.plugin.check.is_federated_directory_ready.check import federated_directory


class FederatedTarget:
    """Which file of the federation holds a thing, by its GlobalId: an element, or the annotation of a federated layout of a drawing, by the index of the elements."""

    @classmethod
    def file_of(cls, project_path: Path, guid: str) -> Path:
        found: List[Path] = [project_path / entry["file"] for entry in IfcElementIndex.read(project_path) if entry["guid"] == guid]
        if len(found) != 1:
            raise LookupError(f"The federation has {len(found)} files with the element or drawing view {guid}, and it has to have exactly one.")
        path: Path = found[0].resolve()
        if path.parent != federated_directory(project_path).resolve() or path.suffix.lower() != ".ifc":
            raise ValueError(f"{path} is not an IFC file of the federation of the project; only those are changed.")
        if not path.is_file():
            raise FileNotFoundError(f"The file {path} of {guid} is in the index and is not in the project.")

        return path
