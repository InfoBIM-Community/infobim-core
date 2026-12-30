"""The IFC models an evaluation reads: one file, or the federation."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.ifc.adapter.models import IfcProjectModels
from infobim.ifc.adapter.readonly_model import IfcReadonlyModel


class EvaluationScope:
    """Resolve ``--federated`` or ``--ifc-model-path`` to files and, for the federation, GlobalIds."""

    @classmethod
    def resolve(
        cls,
        project_path: Path,
        federated: bool,
        model_path: Optional[str],
    ) -> Dict[str, Any]:
        """
        The scope of an evaluation.

        Raises:
            ValueError: neither or both of the federation and a model path were named.
            FileNotFoundError: the named model, or a federated file, is missing.
            LookupError: the project's RO-Crate cannot be read, or the federation is empty.
        """
        if federated and model_path:
            raise ValueError("Name either --federated or --ifc-model-path, not both.")
        if not federated and not model_path:
            raise ValueError("Name --federated or --ifc-model-path.")
        if federated:
            return cls._federated(project_path)
        return cls._model(project_path, str(model_path))

    @classmethod
    def _model(cls, project_path: Path, requested: str) -> Dict[str, Any]:
        for candidate in (Path(requested).expanduser(), project_path / requested):
            if candidate.is_file():
                resolved: Path = candidate.resolve()
                return {
                    "kind": "model",
                    "models": [resolved],
                    "relative": [cls._relative(project_path, resolved)],
                    "global_ids": None,
                }
        declared: Optional[List[Path]] = IfcProjectModels.paths(project_path)
        if declared is None:
            raise LookupError("The project's RO-Crate could not be read.")
        raise FileNotFoundError(f"{requested} is not an IFC model file.")

    @classmethod
    def _federated(cls, project_path: Path) -> Dict[str, Any]:
        entries: List[Dict[str, Any]] = IfcElementIndex.read(project_path)
        if not entries:
            raise LookupError("The federation of the project has no elements.")
        files: List[Path] = []
        seen: Set[str] = set()
        global_ids: Set[str] = set()
        for entry in entries:
            global_ids.add(str(entry["guid"]))
            relative: str = str(entry["file"])
            path: Path = (project_path / relative).resolve()
            if not path.is_file():
                raise FileNotFoundError(f"The federated file {relative} is in the index and is not in the project.")
            key: str = str(path)
            if key not in seen:
                seen.add(key)
                files.append(path)
        return {
            "kind": "federated",
            "models": files,
            "relative": [cls._relative(project_path, path) for path in files],
            "global_ids": global_ids,
        }

    @staticmethod
    def open_models(paths: List[Path]) -> List[Tuple[Path, Any]]:
        """Open each model for reading."""
        IfcReadonlyModel.require()
        return [(path, IfcReadonlyModel.open(path)) for path in paths]

    @staticmethod
    def _relative(project_path: Path, path: Path) -> str:
        try:
            return path.resolve().relative_to(project_path.resolve()).as_posix()
        except ValueError:
            return str(path)
