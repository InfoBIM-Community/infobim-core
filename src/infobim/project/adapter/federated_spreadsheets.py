from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple
from uuid import uuid4

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, XSD

from infobim.project.domain.model.contract import ProjectContract


class FederatedSpreadsheets:
    """
    The Excel workbooks of the project that are federated, and the dictionary of each one, in
    ``payload/triple/federated_spreadsheets.ttl`` of the reserved dataset.

    A federated workbook is a ``FederatedSpreadsheet`` resource: the file it is in (relative to the project) and its
    entries. An entry is a ``SpreadsheetEntry``: the place it has in the dictionary of the workbook (``index``, from one,
    in the order the entries were made, and never changed, even when an entry before it is removed), the element it is about, by its GlobalId and its IFC class
    when it was made, and the property the value is of: an attribute of the element, or a property of one of its property
    sets; or a sum: the sum of a quantity (a property of a property set or quantity set) of the elements of an IFC class whose
    name matches a name filter (``namePattern``), with no element. The dictionary of a workbook is what this file says: the sheet of the workbook is written from it, and what a
    person changes in the sheet is put back. The values are not kept here, they are the ones of the federation.
    """

    SPREADSHEET_CLASS: ClassVar[str] = "FederatedSpreadsheet"
    ENTRY_CLASS: ClassVar[str] = "SpreadsheetEntry"
    SPREADSHEET_BASE: ClassVar[str] = "urn:infobim:federatedspreadsheet/"

    @staticmethod
    def path(project_path: Path) -> Path:
        return project_path.joinpath(
            ProjectContract.DATASET_NAME,
            ProjectContract.PAYLOAD_DIRECTORY_NAME,
            ProjectContract.TRIPLE_DIRECTORY_NAME,
            ProjectContract.FEDERATED_SPREADSHEETS_FILE_NAME,
        )

    @classmethod
    def read(cls, project_path: Path) -> List[Dict[str, Any]]:
        """
        The federated workbooks, by file: each one as ``{file, entries}``, the entries in the order of their index, each
        as ``{index, guid, ifc_class, property_set, property, name_pattern, unit}`` (``unit`` is the one the person chose when the model had none, else None; ``property_set`` is None for an attribute; for a
        sum, ``name_pattern`` is the name filter and ``guid`` is None, else ``name_pattern`` is None). A project with no file has no workbook federated.
        """
        graph: Graph = cls._graph(project_path)
        ns: Namespace = Namespace(ProjectContract.INFOBIM_NAMESPACE)
        spreadsheets: List[Dict[str, Any]] = []
        for subject in graph.subjects(RDF.type, ns[cls.SPREADSHEET_CLASS]):
            entries: List[Dict[str, Any]] = []
            for entry in graph.subjects(ns["spreadsheet"], subject):
                group: Any = graph.value(entry, ns["propertySet"])
                pattern: Any = graph.value(entry, ns["namePattern"])
                unit: Any = graph.value(entry, ns["unit"])
                entries.append({
                    "index": int(graph.value(entry, ns["index"])),
                    "guid": None if pattern is not None else str(graph.value(entry, ns["globalId"])),
                    "ifc_class": str(graph.value(entry, ns["ifcClass"])),
                    "property_set": None if group is None else str(group),
                    "property": str(graph.value(entry, ns["property"])),
                    "name_pattern": None if pattern is None else str(pattern),
                    "unit": None if unit is None else str(unit),
                })
            spreadsheets.append({"file": str(graph.value(subject, ns["file"])), "entries": sorted(entries, key=lambda item: item["index"])})

        return sorted(spreadsheets, key=lambda item: item["file"])

    @classmethod
    def find(cls, project_path: Path, file: str) -> Dict[str, Any]:
        """
        The federated workbook of the file.

        Raises:
            LookupError: the workbook is not federated.
        """
        found: List[Dict[str, Any]] = [item for item in cls.read(project_path) if item["file"] == file]
        if not found:
            raise LookupError(f"The workbook {file} is not federated in the project.")

        return found[0]

    @classmethod
    def federate(cls, project_path: Path, file: str) -> None:
        """
        Federate the workbook.

        Raises:
            ValueError: the workbook is federated already.
        """
        if any(item["file"] == file for item in cls.read(project_path)):
            raise ValueError(f"The workbook {file} is federated already.")
        graph: Graph = cls._graph(project_path)
        ns: Namespace = Namespace(ProjectContract.INFOBIM_NAMESPACE)
        subject: URIRef = URIRef(f"{cls.SPREADSHEET_BASE}{uuid4()}")
        graph.add((subject, RDF.type, ns[cls.SPREADSHEET_CLASS]))
        graph.add((subject, ns["file"], Literal(file)))
        cls._save(project_path, graph)

    @classmethod
    def unfederate(cls, project_path: Path, file: str) -> int:
        """
        Take the workbook out of the federation, with its dictionary, and say how many entries it had. The workbook, and the sheet of it that
        the dictionary was written in, are not changed: they are the person's.

        Raises:
            LookupError: the workbook is not federated.
        """
        spreadsheet: Dict[str, Any] = cls.find(project_path, file)
        graph: Graph = cls._graph(project_path)
        ns: Namespace = Namespace(ProjectContract.INFOBIM_NAMESPACE)
        owner: URIRef = next(
            subject for subject in graph.subjects(ns["file"], Literal(file)) if (subject, RDF.type, ns[cls.SPREADSHEET_CLASS]) in graph
        )
        for entry in list(graph.subjects(ns["spreadsheet"], owner)):
            graph.remove((entry, None, None))
        graph.remove((owner, None, None))
        cls._save(project_path, graph)

        return len(spreadsheet["entries"])

    @classmethod
    def add_entry(cls, project_path: Path, file: str, guid: str, ifc_class: str, property_set: Optional[str], property_name: str, unit: Optional[str]) -> int:
        """
        Add an entry to the dictionary of the workbook, after the ones it has, and return its index.

        Raises:
            LookupError: the workbook is not federated.
            ValueError: the dictionary has the value already.
        """
        spreadsheet: Dict[str, Any] = cls.find(project_path, file)
        for entry in spreadsheet["entries"]:
            if entry["guid"] == guid and entry["property_set"] == property_set and entry["property"] == property_name:
                raise ValueError(f"The dictionary of {file} has the value already, in the row {entry['index'] + 1}.")
        graph: Graph = cls._graph(project_path)
        ns: Namespace = Namespace(ProjectContract.INFOBIM_NAMESPACE)
        index, entry_subject = cls._new_entry(graph, ns, spreadsheet, file, ifc_class)
        graph.add((entry_subject, ns["globalId"], Literal(guid)))
        if property_set is not None:
            graph.add((entry_subject, ns["propertySet"], Literal(property_set)))
        graph.add((entry_subject, ns["property"], Literal(property_name)))
        if unit is not None:
            graph.add((entry_subject, ns["unit"], Literal(unit)))
        cls._save(project_path, graph)

        return index

    @classmethod
    def add_sum(cls, project_path: Path, file: str, ifc_class: str, name_pattern: str, property_set: str, property_name: str, unit: Optional[str]) -> int:
        """
        Add a sum to the dictionary of the workbook, after the entries it has, and return its index: the sum of the quantity of
        the elements of the IFC class whose name matches the name filter.

        Raises:
            LookupError: the workbook is not federated.
            ValueError: the dictionary has the sum already.
        """
        spreadsheet: Dict[str, Any] = cls.find(project_path, file)
        for entry in spreadsheet["entries"]:
            if (entry["name_pattern"], entry["ifc_class"], entry["property_set"], entry["property"]) == (name_pattern, ifc_class, property_set, property_name):
                raise ValueError(f"The dictionary of {file} has the sum already, in the row {entry['index'] + 1}.")
        graph: Graph = cls._graph(project_path)
        ns: Namespace = Namespace(ProjectContract.INFOBIM_NAMESPACE)
        index, entry_subject = cls._new_entry(graph, ns, spreadsheet, file, ifc_class)
        graph.add((entry_subject, ns["namePattern"], Literal(name_pattern)))
        graph.add((entry_subject, ns["propertySet"], Literal(property_set)))
        graph.add((entry_subject, ns["property"], Literal(property_name)))
        if unit is not None:
            graph.add((entry_subject, ns["unit"], Literal(unit)))
        cls._save(project_path, graph)

        return index

    @classmethod
    def remove_entry(cls, project_path: Path, file: str, index: int) -> None:
        """
        Remove the entry of the dictionary of the workbook that has the index. The other entries keep their index, so the
        row of each one in the sheet stays where it is, and the row of the removed one is left empty.

        Raises:
            LookupError: the workbook is not federated, or has no entry with the index.
        """
        spreadsheet: Dict[str, Any] = cls.find(project_path, file)
        if not any(entry["index"] == index for entry in spreadsheet["entries"]):
            raise LookupError(f"The dictionary of {file} has no entry with the index {index}.")
        graph: Graph = cls._graph(project_path)
        ns: Namespace = Namespace(ProjectContract.INFOBIM_NAMESPACE)
        owner: URIRef = next(
            subject for subject in graph.subjects(ns["file"], Literal(file)) if (subject, RDF.type, ns[cls.SPREADSHEET_CLASS]) in graph
        )
        graph.remove((URIRef(f"{owner}/entry/{index}"), None, None))
        cls._save(project_path, graph)

    @classmethod
    def _new_entry(cls, graph: Graph, ns: Namespace, spreadsheet: Dict[str, Any], file: str, ifc_class: str) -> Tuple[int, URIRef]:
        """The index and the resource of a new entry of the workbook, in the graph, with what every entry has."""
        owner: URIRef = next(
            subject for subject in graph.subjects(ns["file"], Literal(file)) if (subject, RDF.type, ns[cls.SPREADSHEET_CLASS]) in graph
        )
        index: int = max([0, *(entry["index"] for entry in spreadsheet["entries"])]) + 1
        entry_subject: URIRef = URIRef(f"{owner}/entry/{index}")
        graph.add((entry_subject, RDF.type, ns[cls.ENTRY_CLASS]))
        graph.add((entry_subject, ns["spreadsheet"], owner))
        graph.add((entry_subject, ns["index"], Literal(index, datatype=XSD.integer)))
        graph.add((entry_subject, ns["ifcClass"], Literal(ifc_class)))

        return index, entry_subject

    @classmethod
    def _graph(cls, project_path: Path) -> Graph:
        graph: Graph = Graph()
        graph.bind("infobim", Namespace(ProjectContract.INFOBIM_NAMESPACE))
        target: Path = cls.path(project_path)
        if target.is_file():
            graph.parse(str(target), format="turtle")

        return graph

    @classmethod
    def _save(cls, project_path: Path, graph: Graph) -> None:
        target: Path = cls.path(project_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        graph.serialize(destination=str(target), format="turtle")
