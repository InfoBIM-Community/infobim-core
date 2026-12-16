from pathlib import Path
from typing import Any, Dict, List, Optional

from rdflib import Graph, Literal, Namespace

from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.project.adapter.federated_spreadsheets import FederatedSpreadsheets
from infobim.project.domain.model.contract import ProjectContract


class PathReferences:
    """
    What the reserved dataset of a project says of the files of the project, by their path relative to it, which has to
    say where a file went when it moved: the IFC file each federated element was copied from, the drawing each federated
    layout is of, and the workbooks that are federated.

    A reference to a file is its path, and a reference to a file in a folder that moves is the path with the folder's new
    place. Every other reference is left as it is.
    """

    @staticmethod
    def relocated(value: str, old: str, new: str) -> Optional[str]:
        """
        Where the file the path names is when ``old`` moved to ``new``: none when it is not in what moved.
        """
        if value == old:
            return new
        if value.startswith(f"{old}/"):
            return f"{new}{value[len(old):]}"

        return None

    @classmethod
    def spreadsheets(cls, project_path: Path, old: str, new: str) -> int:
        """
        Put the new path in the registry of the federated workbooks, and say how many it changed.
        """
        return cls._literals(FederatedSpreadsheets.path(project_path), "file", old, new)

    @classmethod
    def element_drawings(cls, project_path: Path, old: str, new: str) -> int:
        """
        Put the new path in the index of the federated elements, on the layouts of a drawing that moved, and say how many
        it changed.
        """
        return cls._literals(IfcElementIndex.path(project_path), "drawing", old, new)

    @classmethod
    def ifc_originals(cls, project_path: Path, old: str, new: str) -> Dict[str, int]:
        """
        Put the new path in the reference every federated element has to the IFC file it was copied from, and say how many
        references each file of the federation had changed.
        """
        import ifcopenshell

        folder: Path = project_path.joinpath(
            ProjectContract.DATASET_NAME,
            ProjectContract.PAYLOAD_DIRECTORY_NAME,
            ProjectContract.FEDERATED_DIRECTORY_NAME,
        )
        changed: Dict[str, int] = {}
        if not folder.is_dir():
            return changed

        file: Path
        for file in sorted(folder.rglob("*.ifc")):
            if b"IFCDOCUMENTREFERENCE" not in file.read_bytes().upper():
                continue
            model: Any = ifcopenshell.open(str(file))
            count: int = 0
            reference: Any
            for reference in model.by_type("IfcDocumentReference"):
                location: Any = reference.Location
                moved: Optional[str] = cls.relocated(location, old, new) if isinstance(location, str) else None
                if moved is not None:
                    reference.Location = moved
                    count += 1
            if count:
                model.write(str(file))
                changed[file.relative_to(project_path).as_posix()] = count

        return changed

    @classmethod
    def _literals(cls, file: Path, predicate: str, old: str, new: str) -> int:
        """
        Replace, in the turtle file, the paths the objects of ``predicate`` hold that are in what moved.
        """
        if not file.is_file():
            return 0

        graph: Graph = Graph()
        graph.parse(str(file), format="turtle")
        ns: Namespace = Namespace(ProjectContract.INFOBIM_NAMESPACE)
        changes: List[Any] = []
        for subject, _, value in graph.triples((None, ns[predicate], None)):
            moved: Optional[str] = cls.relocated(str(value), old, new)
            if moved is not None:
                changes.append((subject, value, moved))
        for subject, value, moved in changes:
            graph.remove((subject, ns[predicate], value))
            graph.add((subject, ns[predicate], Literal(moved)))
        if changes:
            graph.bind("infobim", ns)
            graph.serialize(destination=str(file), format="turtle")

        return len(changes)
