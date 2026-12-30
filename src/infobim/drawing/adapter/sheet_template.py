import shutil
import uuid
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, RDF, SDO

from ontobdc.container.adapter.entity_dataset import EntityDatasets
from ontobdc.container.plugin.capability.transformation.dataset_found import DatasetFoundCapability
from ontobdc.container.plugin.capability.transformation.facade_located import FacadeLocatedCapability
from ontobdc.container.plugin.machine.entity_write.machine import EntityWriteRequest

from infobim.drawing.adapter.sheet_dxf import SheetTemplateDxf
from infobim.drawing.domain.model.sheet_template import SheetTemplateContract
from infobim.project.domain.model.contract import ProjectContract


class SheetTemplateStore:
    """
    Keep sheet templates as entities of the project.

    The ontology and facade ship with InfoBIM and are copied into the project's
    ``.__ontobdc__/ontology/resource`` so the name ``SheetTemplate`` resolves.
    The dataset of the entity keeps the triples in its ``payload/triple``. The
    reserved dataset also keeps an index in ``payload/triple/sheet_templates.ttl``,
    the same place as the other InfoBIM mappings.
    """

    INFOBIM: ClassVar[Namespace] = Namespace(ProjectContract.INFOBIM_NAMESPACE)
    ENCODING: ClassVar[str] = "utf-8"
    CONTAINER_ONTOLOGY: ClassVar[Path] = Path(".__ontobdc__") / "ontology" / "resource"

    @classmethod
    def packaged_ontology(cls) -> Path:
        return Path(__file__).resolve().parents[1] / "ontology" / SheetTemplateContract.ONTOLOGY_FILE_NAME

    @classmethod
    def packaged_fixture(cls) -> Path:
        return Path(__file__).resolve().parents[1] / "fixture" / SheetTemplateContract.FIXTURE_FILE_NAME

    @classmethod
    def install_ontology(cls, project_path: Path) -> Path:
        source: Path = cls.packaged_ontology()
        if not source.is_file():
            raise FileNotFoundError(f"The SheetTemplate ontology is not packaged at {source}.")
        destination_dir: Path = project_path / cls.CONTAINER_ONTOLOGY
        destination_dir.mkdir(parents=True, exist_ok=True)
        destination: Path = destination_dir / source.name
        shutil.copyfile(source, destination)
        return destination

    @classmethod
    def ensure_dataset(cls, project_path: Path, root_path: str) -> Path:
        cls.install_ontology(project_path)
        existing: Optional[Path] = EntityDatasets.first(project_path, SheetTemplateContract.ENTITY_IRI)
        if existing is not None:
            resource: Path = existing / "ontology" / "resource"
            resource.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(cls.packaged_ontology(), resource / SheetTemplateContract.ONTOLOGY_FILE_NAME)
            cls._ensure_triple_file(existing)
            return existing

        from ontobdc.cli.adapter.context import IsolatedCliContextAdapter

        context: Any = IsolatedCliContextAdapter([], root_dir=root_path)
        context.set_parameter_value(EntityWriteRequest.CONTAINER_PATH_KEY, str(project_path))
        context.set_parameter_value(EntityWriteRequest.ENTITY_IRI_KEY, SheetTemplateContract.ENTITY_IRI)
        FacadeLocatedCapability().execute(context)
        made: Dict[str, Any] = DatasetFoundCapability().execute(context)
        dataset_path: Path = Path(made["dataset_path"])
        cls._ensure_triple_file(dataset_path)
        return dataset_path

    @classmethod
    def register(
        cls,
        project_path: Path,
        root_path: str,
        drawing: Path,
        name: str,
        paper_size: str,
    ) -> Dict[str, Any]:
        if not name.strip():
            raise ValueError("A sheet template needs a name.")
        paper: str = SheetTemplateDxf.require_paper_size(paper_size)
        source: Path = drawing.expanduser().resolve()
        if not source.is_file():
            raise FileNotFoundError(f"The template DXF {source} is not a file.")
        relative: Path = cls._place_drawing(project_path, source)
        fields: List[str] = SheetTemplateDxf.fields_of(project_path / relative)
        dataset_path: Path = cls.ensure_dataset(project_path, root_path)
        global_id: str = str(uuid.uuid4())
        record: Dict[str, Any] = {
            "global_id": global_id,
            "name": name.strip(),
            "drawing": relative.as_posix(),
            "paper_size": paper,
            "title_block_fields": fields,
        }
        cls.write(dataset_path, record)
        cls.write_index(project_path, record)
        return record

    @classmethod
    def list(cls, project_path: Path) -> List[Dict[str, Any]]:
        dataset_path: Optional[Path] = EntityDatasets.first(project_path, SheetTemplateContract.ENTITY_IRI)
        if dataset_path is None:
            return []
        file: Path = cls.triple_file(dataset_path)
        if not file.is_file():
            return []
        graph: Graph = Graph()
        graph.parse(str(file), format="turtle")
        records: List[Dict[str, Any]] = []
        for subject in graph.subjects(RDF.type, URIRef(SheetTemplateContract.ENTITY_IRI)):
            records.append(cls._record(graph, subject))
        return sorted(records, key=lambda item: item["name"])

    @classmethod
    def get(cls, project_path: Path, global_id: str) -> Dict[str, Any]:
        for record in cls.list(project_path):
            if record["global_id"] == global_id:
                return record
        raise LookupError(f"The project has no sheet template {global_id}.")

    @classmethod
    def refresh_derived(cls, project_path: Path, global_id: str) -> Dict[str, Any]:
        """Re-read ATTDEF tags after the drawing or paper size of a template changed."""
        record: Dict[str, Any] = cls.get(project_path, global_id)
        drawing: Path = project_path / record["drawing"]
        record["paper_size"] = SheetTemplateDxf.require_paper_size(record["paper_size"])
        record["title_block_fields"] = SheetTemplateDxf.fields_of(drawing)
        dataset_path: Path = EntityDatasets.first(project_path, SheetTemplateContract.ENTITY_IRI)
        if dataset_path is None:
            raise LookupError("The project has no SheetTemplate dataset.")
        cls.write(dataset_path, record)
        cls.write_index(project_path, record)
        return record

    @classmethod
    def write(cls, dataset_path: Path, record: Dict[str, Any]) -> None:
        file: Path = cls._ensure_triple_file(dataset_path)
        graph: Graph = Graph()
        graph.parse(str(file), format="turtle")
        subject: URIRef = URIRef(f"{SheetTemplateContract.SUBJECT_BASE}{record['global_id']}")
        graph.remove((subject, None, None))
        graph.add((subject, RDF.type, URIRef(SheetTemplateContract.ENTITY_IRI)))
        graph.add((subject, DCTERMS.identifier, Literal(record["global_id"])))
        graph.add((subject, cls.INFOBIM.globalId, Literal(record["global_id"])))
        graph.add((subject, SDO.name, Literal(record["name"])))
        graph.add((subject, DCTERMS.source, Literal(record["drawing"])))
        graph.add((subject, cls.INFOBIM.paperSize, Literal(record["paper_size"])))
        for tag in record["title_block_fields"]:
            graph.add((subject, cls.INFOBIM.titleBlockField, Literal(tag)))
        cls._write_graph(file, graph)

    @classmethod
    def write_index(cls, project_path: Path, record: Dict[str, Any]) -> None:
        file: Path = cls.index_file(project_path)
        file.parent.mkdir(parents=True, exist_ok=True)
        graph: Graph = Graph()
        if file.is_file():
            graph.parse(str(file), format="turtle")
        graph.bind("infobim", cls.INFOBIM)
        subject: URIRef = URIRef(f"{SheetTemplateContract.SUBJECT_BASE}{record['global_id']}")
        graph.remove((subject, None, None))
        graph.add((subject, RDF.type, cls.INFOBIM.SheetTemplate))
        graph.add((subject, cls.INFOBIM.globalId, Literal(record["global_id"])))
        graph.add((subject, cls.INFOBIM.name, Literal(record["name"])))
        graph.add((subject, cls.INFOBIM.drawing, Literal(record["drawing"])))
        graph.add((subject, cls.INFOBIM.paperSize, Literal(record["paper_size"])))
        for tag in record["title_block_fields"]:
            graph.add((subject, cls.INFOBIM.titleBlockField, Literal(tag)))
        cls._write_graph(file, graph)

    @classmethod
    def triple_file(cls, dataset_path: Path) -> Path:
        return dataset_path / "payload" / "triple" / SheetTemplateContract.TRIPLE_FILE_NAME

    @classmethod
    def index_file(cls, project_path: Path) -> Path:
        return (
            project_path
            / ProjectContract.DATASET_NAME
            / ProjectContract.PAYLOAD_DIRECTORY_NAME
            / ProjectContract.TRIPLE_DIRECTORY_NAME
            / SheetTemplateContract.INDEX_FILE_NAME
        )

    @classmethod
    def _ensure_triple_file(cls, dataset_path: Path) -> Path:
        file: Path = cls.triple_file(dataset_path)
        file.parent.mkdir(parents=True, exist_ok=True)
        if not file.is_file():
            graph: Graph = Graph()
            graph.bind("infobim", cls.INFOBIM)
            graph.bind("schema", SDO)
            graph.bind("dcterms", DCTERMS)
            cls._write_graph(file, graph)
        return file

    @classmethod
    def _record(cls, graph: Graph, subject: Any) -> Dict[str, Any]:
        identifier: Any = graph.value(subject, DCTERMS.identifier) or graph.value(subject, cls.INFOBIM.globalId)
        if identifier is None:
            raise ValueError(f"The sheet template {subject} has no global id.")
        fields: List[str] = sorted(str(value) for value in graph.objects(subject, cls.INFOBIM.titleBlockField))
        if not fields:
            raise ValueError(f"The sheet template {identifier} has no title block field.")
        return {
            "global_id": str(identifier),
            "name": str(graph.value(subject, SDO.name) or ""),
            "drawing": str(graph.value(subject, DCTERMS.source) or ""),
            "paper_size": str(graph.value(subject, cls.INFOBIM.paperSize) or ""),
            "title_block_fields": fields,
        }

    @classmethod
    def _place_drawing(cls, project_path: Path, source: Path) -> Path:
        try:
            return source.relative_to(project_path)
        except ValueError:
            destination: Path = project_path / source.name
            if destination.exists() and destination.resolve() != source:
                raise FileExistsError(
                    f"The project already has {destination.name}, and the template DXF was not copied over it."
                )
            if not destination.exists():
                shutil.copyfile(source, destination)
            return Path(source.name)

    @staticmethod
    def _write_graph(file: Path, graph: Graph) -> None:
        temporary: Path = file.with_name(f"{file.name}.tmp")
        temporary.write_bytes(graph.serialize(format="turtle", encoding="utf-8"))
        temporary.replace(file)
