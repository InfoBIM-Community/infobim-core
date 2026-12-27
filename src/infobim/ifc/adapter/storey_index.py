from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from rdflib import XSD, Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF

from infobim.project.domain.model.contract import ProjectContract


class IfcStoreyIndex:
    """
    The storeys of the federation, indexed in ``payload/triple/federated_storeys.ttl`` of the reserved dataset.

    Each storey of the federation (a file of the federation directory named by its GlobalId) is a ``FederatedStorey``
    resource with its GlobalId, its name, the file it is in (relative to the project), and, when it has them, its height in
    metres and its footprint, the bounding box in plan: ``minX``, ``minY``, ``maxX``, ``maxY``. The index is what finding a
    coincident storey reads, so that the files of the federation need not be opened to look. A project with no index file
    has no storey in the federation yet: the index is empty.
    """

    CLASS: ClassVar[str] = "FederatedStorey"
    FIELDS: ClassVar[Tuple[str, ...]] = ("minX", "minY", "maxX", "maxY")
    SUBJECT_BASE: ClassVar[str] = "urn:infobim:federatedstorey/"

    @staticmethod
    def path(project_path: Path) -> Path:
        return project_path.joinpath(
            ProjectContract.DATASET_NAME,
            ProjectContract.PAYLOAD_DIRECTORY_NAME,
            ProjectContract.TRIPLE_DIRECTORY_NAME,
            ProjectContract.FEDERATED_STOREYS_FILE_NAME,
        )

    @classmethod
    def read(cls, project_path: Path) -> List[Dict[str, Any]]:
        """The storeys of the index: guid, name, file, and height and footprint when the storey has them."""
        file: Path = cls.path(project_path)
        if not file.is_file():
            return []
        graph: Graph = Graph()
        graph.parse(str(file), format="turtle")
        ns: Namespace = Namespace(ProjectContract.INFOBIM_NAMESPACE)
        entries: List[Dict[str, Any]] = []
        for subject in sorted(graph.subjects(RDF.type, ns[cls.CLASS])):
            entry: Dict[str, Any] = {"guid": str(graph.value(subject, ns["globalId"])), "file": str(graph.value(subject, ns["file"]))}
            name: Any = graph.value(subject, ns["name"])
            entry["name"] = None if name is None else str(name)
            elevation: Any = graph.value(subject, ns["elevation"])
            entry["elevation"] = None if elevation is None else float(elevation)
            box: List[Any] = [graph.value(subject, ns[field]) for field in cls.FIELDS]
            entry["footprint"] = None if any(value is None for value in box) else [float(value) for value in box]
            entries.append(entry)

        return entries

    @classmethod
    def has(cls, project_path: Path, guid: str) -> bool:
        return any(entry["guid"] == guid for entry in cls.read(project_path))

    @classmethod
    def remove(cls, project_path: Path, guids: List[str]) -> None:
        """Take out of the index the storeys among these GlobalIds; the ones that are not storeys of it are not in it."""
        target: Path = cls.path(project_path)
        if not target.is_file():
            return
        graph: Graph = Graph()
        graph.parse(str(target), format="turtle")
        for guid in guids:
            graph.remove((URIRef(cls.SUBJECT_BASE + guid), None, None))
        graph.serialize(destination=str(target), format="turtle")

    @classmethod
    def add(cls, project_path: Path, guid: str, name: Optional[str], file: str, elevation: Optional[float], footprint: Optional[List[float]]) -> None:
        """Write the storey in the index, the whole of what the index says of it replaced."""
        ns: Namespace = Namespace(ProjectContract.INFOBIM_NAMESPACE)
        target: Path = cls.path(project_path)
        graph: Graph = Graph()
        if target.is_file():
            graph.parse(str(target), format="turtle")
        graph.bind("infobim", ns)
        subject: URIRef = URIRef(cls.SUBJECT_BASE + guid)
        graph.remove((subject, None, None))
        graph.add((subject, RDF.type, ns[cls.CLASS]))
        graph.add((subject, ns["globalId"], Literal(guid)))
        graph.add((subject, ns["file"], Literal(file)))
        if name is not None:
            graph.add((subject, ns["name"], Literal(name)))
        if elevation is not None:
            graph.add((subject, ns["elevation"], Literal(elevation, datatype=XSD.double)))
        if footprint is not None:
            for field, value in zip(cls.FIELDS, footprint):
                graph.add((subject, ns[field], Literal(value, datatype=XSD.double)))
        target.parent.mkdir(parents=True, exist_ok=True)
        graph.serialize(destination=str(target), format="turtle")
