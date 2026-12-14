from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Set, Tuple

from rdflib import Graph, Literal, Namespace, URIRef

from ontobdc.container.adapter.entity_facade import EntityFacadeLocator
from ontobdc.container.adapter.entity_rules import EntityFieldRules

from infobim.ifc.adapter.element_attributes import IfcElementAttributes
from infobim.ifc.adapter.element_classes import IfcElementClasses
from infobim.ifc.adapter.property_set_triples import IfcPropertySetTriples
from infobim.ifc.adapter.triple_model import IfcModelFromTriples
from infobim.project.adapter.units import ProjectUnits
from infobim.project.domain.model.contract import ProjectContract


class IfcProjectDescriptor:
    """
    The IfcProject of the project as one entity, the way an IfcElement is one: its attributes and its property sets, with the
    dataset that keeps it, so that it is read and changed with the commands that read and change an element
    (``infobim ifc --guid <GlobalId> --ifc-model-path .__infobim__ --inspect|--pset|--update``).

    It is not in an IFC file. The IfcProject is in the descriptor of the project (``payload/triple/ifc_project.ttl``), which is
    the source of truth of the IfcProject that the models copy, so what is read is an IFC model made from the descriptor
    (``IfcModelFromTriples`` and ``IfcPropertySetTriples``) and what is changed is written back to the descriptor, never to a model.
    The name and the description are the ones the Database changes too: they are the same triples.
    """

    TYPE: ClassVar[str] = "IfcProject"
    #: The attribute of the IfcProject, by the field of the facade of IfcProject that shows it.
    FACADE_ATTRIBUTES: ClassVar[Dict[str, str]] = {
        "global_id": "GlobalId",
        "name": "Name",
        "description": "Description",
    }
    #: The property of the descriptor an attribute of the IfcProject is written to; the other properties that name it in ``IfcModelFromTriples`` are taken out.
    WRITTEN: ClassVar[Dict[str, str]] = {
        "Name": "name_IfcRoot",
        "Description": "description_IfcRoot",
        "ObjectType": "objectType_IfcContext",
        "LongName": "longName_IfcContext",
        "Phase": "phase_IfcContext",
    }
    ELEMENT: ClassVar[str] = "IfcElement"
    CLASS_FIELD: ClassVar[str] = "ifc_class"

    @staticmethod
    def holds(project_path: Path, requested: Path) -> bool:
        """Whether the model the request names is the reserved dataset of the project, which is where the descriptor is."""
        dataset: Path = project_path.joinpath(ProjectContract.DATASET_NAME).resolve()
        return any(candidate.resolve() == dataset for candidate in (requested.expanduser(), project_path / requested))

    @staticmethod
    def is_descriptor(project_path: Path, path: Path) -> bool:
        """Whether the path is the file of the descriptor: what ``locate`` answers for the IfcProject, in place of the file of a model."""
        return path == ProjectUnits.descriptor_path(project_path)

    @classmethod
    def locate(cls, project_path: Path, guid: str) -> Optional[Tuple[Path, Any, Any]]:
        """
        The descriptor, an IFC model made from it, and the IfcProject of the model, or None when the IfcProject has not the GlobalId.

        Raises:
            FileNotFoundError: the project has no IfcProject descriptor.
            LookupError: the descriptor does not declare exactly one IfcProject, or says something more than once.
            ValueError: the descriptor says something of the IfcProject that is not kept.
        """
        schema: str = IfcElementClasses.schema_of(project_path)
        model: Any = IfcModelFromTriples().create(project_path, schema)
        IfcPropertySetTriples.attach(model, project_path)
        project: Any = model.by_type(cls.TYPE)[0]
        if project.GlobalId != guid:
            return None

        return ProjectUnits.descriptor_path(project_path), model, project

    @classmethod
    def dataset(cls, project_path: Path, project: Any) -> Dict[str, Any]:
        """The reserved dataset of the project as the Database lists it, with the IfcProject in it as one detailed entity."""
        _, subject, _ = ProjectUnits.read(project_path)
        facade: Any = EntityFacadeLocator.of(ProjectContract.IFC_PROJECT_CLASS)
        fields: List[Dict[str, Any]] = []
        for field in facade.fields:
            attribute: Optional[str] = cls.FACADE_ATTRIBUTES.get(field.identifier)
            if attribute is None:
                raise ValueError(f"The facade of the IfcProject has the field {field.identifier}, which the information of the project does not know.")
            text: str = str(getattr(project, attribute) or "")
            fields.append({
                "name": field.identifier,
                "labels": field.labels,
                "editable": EntityFieldRules.is_editable(field),
                "values": [text] if text else [],
            })

        fields.append({"name": cls.CLASS_FIELD, "labels": cls._class_labels(), "editable": False, "values": [cls.TYPE]})
        fields.extend(IfcElementAttributes.fields(project))
        return {
            "title": ProjectContract.DATASET_TITLE,
            "path": ProjectContract.DATASET_NAME,
            "entity_types": [ProjectContract.IFC_PROJECT_CLASS],
            "entities": [{
                "iri": str(subject),
                "global_id": str(project.GlobalId),
                "name": str(project.Name or ""),
                "type": cls.TYPE,
                "fields": fields,
            }],
        }

    @classmethod
    def update(cls, project_path: Path, project: Any, changes: Dict[str, Any]) -> List[str]:
        """
        Change the IfcProject, and write the descriptor, when something changed; returns the fields that changed.
        The fields that can be changed are the ones the facade of IfcProject declares editable and the attributes of the
        IfcProject that the facade does not show.

        Raises:
            ValueError: a field cannot be changed, or takes a structure, or the text is not a value of it, or a required field is empty.
        """
        facade: Any = EntityFacadeLocator.of(ProjectContract.IFC_PROJECT_CLASS)
        fields: Dict[str, Any] = {field.identifier: field for field in facade.fields}
        attributes: Set[str] = IfcElementAttributes.names(project)
        changed: List[str] = []
        for name, value in changes.items():
            if isinstance(value, (dict, list)):
                raise ValueError(f"The field {name} takes a text, not a structure.")
            text: str = "" if value is None else str(value)
            if name in attributes:
                if text != IfcElementAttributes.text_of(project, name):
                    IfcElementAttributes.assign(project, name, text)
                    changed.append(name)
                continue

            field: Any = fields.get(name)
            attribute: Optional[str] = cls.FACADE_ATTRIBUTES.get(name)
            if field is None or attribute is None or not EntityFieldRules.is_editable(field):
                raise ValueError(f"The field {name} of the IfcProject cannot be changed.")
            if field.required and not text.strip():
                raise ValueError(f"The field {name} is required.")
            if text != str(getattr(project, attribute) or ""):
                setattr(project, attribute, text or None)
                changed.append(name)

        if changed:
            cls.save(project_path, project.file)

        return sorted(changed)

    @classmethod
    def save(cls, project_path: Path, model: Any) -> None:
        """
        Write the IfcProject of the model to the descriptor: its descriptive attributes and its property sets. The rest of what the
        descriptor says (the units, and anything else) is kept as it is, and the file is replaced whole, so it is never left half written.

        Raises:
            ValueError, LookupError: the IfcProject is defined by something the descriptor does not keep; nothing is written then.
        """
        projects: List[Any] = list(model.by_type(cls.TYPE))
        if len(projects) != 1:
            raise LookupError(f"The model has {len(projects)} IfcProject, and the descriptor keeps one.")

        project: Any = projects[0]
        graph, subject, namespace = ProjectUnits.read(project_path)
        for attribute, written in cls.WRITTEN.items():
            cls._write_attribute(graph, subject, namespace, attribute, written, project)
        IfcPropertySetTriples.write(graph, subject, namespace, project)

        graph.bind("ifcowl", Namespace(namespace), replace=True)
        graph.bind("express", Namespace(IfcPropertySetTriples.EXPRESS), replace=True)
        file: Path = ProjectUnits.descriptor_path(project_path)
        temporary: Path = file.with_name(f"{file.name}.tmp")
        temporary.write_bytes(graph.serialize(format="turtle", encoding="utf-8"))
        temporary.replace(file)

    @staticmethod
    def _write_attribute(graph: Graph, subject: URIRef, namespace: str, attribute: str, written: str, project: Any) -> None:
        """Say the attribute of the IfcProject through its property of the descriptor, in place of what was said; no value says nothing."""
        previous: List[Any] = []
        for name, named in IfcModelFromTriples.ATTRIBUTES.items():
            if named == attribute:
                for value in list(graph.objects(subject, URIRef(f"{namespace}{name}"))):
                    previous.append(value)
                    graph.remove((subject, URIRef(f"{namespace}{name}"), value))

        value: Any = getattr(project, attribute)
        if value is None or str(value) == "":
            return

        template: Any = next((kept for kept in previous if isinstance(kept, Literal)), None)
        graph.add((
            subject,
            URIRef(f"{namespace}{written}"),
            Literal(str(value), lang=template.language, datatype=template.datatype) if template is not None and (template.language or template.datatype) else Literal(str(value)),
        ))

    @classmethod
    def _class_labels(cls) -> Dict[str, str]:
        """What the field of the IFC class is called, as the facade of IfcElement names it."""
        facade: Any = EntityFacadeLocator.of(f"{ProjectContract.IFCOWL_NAMESPACE}{cls.ELEMENT}")
        return next(field.labels for field in facade.fields if field.identifier == cls.CLASS_FIELD)
