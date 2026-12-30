from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF

from infobim.drawing.domain.model.sheet_template import DrawingSheetContract
from infobim.project.domain.model.contract import ProjectContract


class DrawingSheetIndex:
    """
    The drawing sheets of the federation, indexed in ``payload/triple/federated_sheets.ttl``.

    Sheets are kept apart from ``federated_elements.ttl`` so they do not enter the spatial
    federation tree. Each sheet is a ``FederatedSheet`` with its GlobalId, name, number,
    template, file and generated DXF when one has been written.
    """

    INFOBIM: ClassVar[Namespace] = Namespace(ProjectContract.INFOBIM_NAMESPACE)

    @classmethod
    def path(cls, project_path: Path) -> Path:
        return (
            project_path
            / ProjectContract.DATASET_NAME
            / ProjectContract.PAYLOAD_DIRECTORY_NAME
            / ProjectContract.TRIPLE_DIRECTORY_NAME
            / DrawingSheetContract.INDEX_FILE_NAME
        )

    @classmethod
    def read(cls, project_path: Path) -> List[Dict[str, Any]]:
        file: Path = cls.path(project_path)
        if not file.is_file():
            return []
        graph: Graph = Graph()
        graph.parse(str(file), format="turtle")
        entries: List[Dict[str, Any]] = []
        for subject in sorted(graph.subjects(RDF.type, cls.INFOBIM[DrawingSheetContract.INDEX_CLASS])):
            generated: Any = graph.value(subject, cls.INFOBIM.generatedDxf)
            entries.append(
                {
                    "guid": str(graph.value(subject, cls.INFOBIM.globalId)),
                    "name": str(graph.value(subject, cls.INFOBIM.name) or ""),
                    "number": str(graph.value(subject, cls.INFOBIM.sheetNumber) or ""),
                    "template": str(graph.value(subject, cls.INFOBIM.sheetTemplate) or ""),
                    "file": str(graph.value(subject, cls.INFOBIM.file) or ""),
                    "generated_dxf": None if generated is None else str(generated),
                }
            )
        return entries

    @classmethod
    def get(cls, project_path: Path, guid: str) -> Dict[str, Any]:
        for entry in cls.read(project_path):
            if entry["guid"] == guid:
                return entry
        raise LookupError(f"The federation has no drawing sheet {guid}.")

    @classmethod
    def add(cls, project_path: Path, entry: Dict[str, Any]) -> None:
        file: Path = cls.path(project_path)
        file.parent.mkdir(parents=True, exist_ok=True)
        graph: Graph = Graph()
        if file.is_file():
            graph.parse(str(file), format="turtle")
        graph.bind("infobim", cls.INFOBIM)
        subject: URIRef = URIRef(f"{DrawingSheetContract.SUBJECT_BASE}{entry['guid']}")
        graph.remove((subject, None, None))
        graph.add((subject, RDF.type, cls.INFOBIM[DrawingSheetContract.INDEX_CLASS]))
        graph.add((subject, cls.INFOBIM.globalId, Literal(entry["guid"])))
        graph.add((subject, cls.INFOBIM.name, Literal(entry["name"])))
        graph.add((subject, cls.INFOBIM.sheetNumber, Literal(entry["number"])))
        graph.add((subject, cls.INFOBIM.sheetTemplate, Literal(entry["template"])))
        graph.add((subject, cls.INFOBIM.file, Literal(entry["file"])))
        generated: Optional[str] = entry.get("generated_dxf")
        if generated:
            graph.add((subject, cls.INFOBIM.generatedDxf, Literal(generated)))
        temporary: Path = file.with_name(f"{file.name}.tmp")
        temporary.write_bytes(graph.serialize(format="turtle", encoding="utf-8"))
        temporary.replace(file)
