from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF

from infobim.project.domain.model.contract import ProjectContract


class IfcElementIndex:
    """
    The elements of the federation, indexed in ``payload/triple/federated_elements.ttl`` of the reserved dataset.

    Each federated element is a ``FederatedElement`` resource with its GlobalId, its name, its IFC class, the file it is in
    (relative to the project) and where it is in the spatial hierarchy: the site, the building, the storey and the space it is
    in, each by its GlobalId and name, for the levels it has. The element that is a layout of a drawing says which: the
    drawing, by its path from the root of the project, and the name of the layout (``Model``, or a sheet); the other
    elements have none. The element says its phase (``phase``, see ``IfcElementPhase``) when it has one. What shows the elements of the federation, as a tree of sites, buildings, storeys and spaces, and
    what tells whether a layout is federated, reads the index and not the files of the federation. A project with no index
    file has no element in the federation yet: the index is empty.
    """

    CLASS: ClassVar[str] = "FederatedElement"
    LEVELS: ClassVar[Tuple[str, ...]] = ("site", "building", "storey", "space")
    SUBJECT_BASE: ClassVar[str] = "urn:infobim:federatedelement/"

    @staticmethod
    def path(project_path: Path) -> Path:
        return project_path.joinpath(
            ProjectContract.DATASET_NAME,
            ProjectContract.PAYLOAD_DIRECTORY_NAME,
            ProjectContract.TRIPLE_DIRECTORY_NAME,
            ProjectContract.FEDERATED_ELEMENTS_FILE_NAME,
        )

    @classmethod
    def read(cls, project_path: Path) -> List[Dict[str, Any]]:
        """
        The elements of the index, by GlobalId: the element, for each level of the hierarchy it is in, ``{guid, name}`` (else None), and,
        for a layout of a drawing, ``layout``: ``{drawing, name}`` (else None), and its ``phase`` (else None).

        Raises:
            ValueError: an element of the index has a drawing and no layout, or a layout and no drawing: it has both or neither.
        """
        file: Path = cls.path(project_path)
        if not file.is_file():
            return []
        graph: Graph = Graph()
        graph.parse(str(file), format="turtle")
        ns: Namespace = Namespace(ProjectContract.INFOBIM_NAMESPACE)
        entries: List[Dict[str, Any]] = []
        for subject in sorted(graph.subjects(RDF.type, ns[cls.CLASS])):
            entry: Dict[str, Any] = {
                "guid": str(graph.value(subject, ns["globalId"])),
                "name": cls._text(graph.value(subject, ns["name"])),
                "ifc_class": str(graph.value(subject, ns["ifcClass"])),
                "file": str(graph.value(subject, ns["file"])),
            }
            for level in cls.LEVELS:
                guid: Any = graph.value(subject, ns[f"{level}Guid"])
                entry[level] = None if guid is None else {"guid": str(guid), "name": cls._text(graph.value(subject, ns[f"{level}Name"]))}
            drawing: Any = graph.value(subject, ns["drawing"])
            layout: Any = graph.value(subject, ns["layout"])
            if (drawing is None) != (layout is None):
                raise ValueError(f"The element {entry['guid']} of the index has a drawing and no layout, or a layout and no drawing, and it has both or neither.")
            entry["layout"] = None if drawing is None else {"drawing": str(drawing), "name": str(layout)}
            entry["phase"] = cls._text(graph.value(subject, ns["phase"]))
            entries.append(entry)

        return entries

    @classmethod
    def add(cls, project_path: Path, entry: Dict[str, Any]) -> None:
        """Write the element in the index, the whole of what the index says of it replaced."""
        ns: Namespace = Namespace(ProjectContract.INFOBIM_NAMESPACE)
        target: Path = cls.path(project_path)
        graph: Graph = Graph()
        if target.is_file():
            graph.parse(str(target), format="turtle")
        graph.bind("infobim", ns)
        subject: URIRef = URIRef(cls.SUBJECT_BASE + str(entry["guid"]))
        graph.remove((subject, None, None))
        graph.add((subject, RDF.type, ns[cls.CLASS]))
        graph.add((subject, ns["globalId"], Literal(entry["guid"])))
        graph.add((subject, ns["ifcClass"], Literal(entry["ifc_class"])))
        graph.add((subject, ns["file"], Literal(entry["file"])))
        if entry["name"] is not None:
            graph.add((subject, ns["name"], Literal(entry["name"])))
        for level in cls.LEVELS:
            place: Optional[Dict[str, Any]] = entry[level]
            if place is None:
                continue
            graph.add((subject, ns[f"{level}Guid"], Literal(place["guid"])))
            if place["name"] is not None:
                graph.add((subject, ns[f"{level}Name"], Literal(place["name"])))
        if entry["phase"] is not None:
            graph.add((subject, ns["phase"], Literal(entry["phase"])))
        layout: Optional[Dict[str, Any]] = entry["layout"]
        if layout is not None:
            graph.add((subject, ns["drawing"], Literal(layout["drawing"])))
            graph.add((subject, ns["layout"], Literal(layout["name"])))
        target.parent.mkdir(parents=True, exist_ok=True)
        graph.serialize(destination=str(target), format="turtle")

    @classmethod
    def remove(cls, project_path: Path, guids: List[str]) -> None:
        """
        Take the elements out of the index, with the whole of what the index says of each, in one writing of it.

        Raises:
            LookupError: the index has no element with one of the GlobalIds; then none is taken out.
        """
        ns: Namespace = Namespace(ProjectContract.INFOBIM_NAMESPACE)
        target: Path = cls.path(project_path)
        graph: Graph = Graph()
        if target.is_file():
            graph.parse(str(target), format="turtle")
        subjects: List[URIRef] = [URIRef(cls.SUBJECT_BASE + guid) for guid in guids]
        for guid, subject in zip(guids, subjects):
            if (subject, RDF.type, ns[cls.CLASS]) not in graph:
                raise LookupError(f"The index of the federation has no element {guid}.")
        for subject in subjects:
            graph.remove((subject, None, None))
        graph.serialize(destination=str(target), format="turtle")

    @staticmethod
    def _text(value: Any) -> Optional[str]:
        return None if value is None else str(value)
