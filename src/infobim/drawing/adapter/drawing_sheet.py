from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional

from infobim.drawing.adapter.sheet_dxf import SheetTemplateDxf
from infobim.drawing.adapter.sheet_index import DrawingSheetIndex
from infobim.drawing.adapter.sheet_template import SheetTemplateStore
from infobim.drawing.domain.model.sheet_template import DrawingSheetContract
from infobim.ifc.adapter.element_classes import IfcElementClasses
from infobim.ifc.adapter.file_validation import IfcFileValidation
from infobim.ifc.adapter.triple_model import IfcModelFromTriples
from infobim.project.domain.model.contract import ProjectContract
from infobim.project.plugin.check.is_federated_directory_ready.check import (
    federated_directory,
    main as check_federated_directory_ready,
)
from infobim.project.plugin.check.is_federated_directory_ready.hotfix import (
    main as create_federated_directory,
)


class DrawingSheet:
    """
    A drawing sheet in the federated IFC of the project.

    ``IfcDocumentInformation`` has no GlobalId, so it cannot be the identity of a
    federated item. The sheet is an ``IfcAnnotation`` (an ``IfcRoot``, as the
    federated drawing layouts already are). That annotation is associated with an
    ``IfcDocumentInformation`` for the sheet, whose ``IfcDocumentReference`` points
    at the template DXF. Paper size, discipline, scale, sheet number and title-block
    values live in ``EPset_Sheet`` and ``EPset_TitleBlock``. ``EPset_SheetViews`` is
    reserved for later placement of model views and is not written in this version.
    """

    REQUIRED_CREATE: ClassVar[tuple[str, ...]] = ("template", "number", "title")

    @classmethod
    def create(
        cls,
        project_path: Path,
        template_id: str,
        number: str,
        title: str,
        discipline: str,
        revision: str,
        scale: str,
    ) -> Dict[str, Any]:
        if not number.strip():
            raise ValueError("A sheet needs a sheet number.")
        if not title.strip():
            raise ValueError("A sheet needs a title.")
        if not discipline.strip():
            raise ValueError("A sheet needs a discipline.")
        if not revision.strip():
            raise ValueError("A sheet needs a revision.")
        if not scale.strip():
            raise ValueError("A sheet needs a scale.")

        template: Dict[str, Any] = SheetTemplateStore.get(project_path, template_id)
        values: Dict[str, str] = {tag: "" for tag in template["title_block_fields"]}
        if "SHEET" in values:
            values["SHEET"] = number.strip()
        if "REVISION" in values:
            values["REVISION"] = revision.strip()
        if "SCALE" in values:
            values["SCALE"] = scale.strip()
        if "PROJECT" in values:
            values["PROJECT"] = project_path.name

        import ifcopenshell.api
        import ifcopenshell.guid

        schema: str = IfcElementClasses.schema_of(project_path)
        model: Any = IfcModelFromTriples().create(project_path, schema)
        guid: str = ifcopenshell.guid.new()
        annotation: Any = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class=DrawingSheetContract.ANNOTATION_CLASS, name=title.strip()
        )
        annotation.GlobalId = guid
        annotation.ObjectType = "DrawingSheet"
        annotation.Description = number.strip()

        document: Any = model.createIfcDocumentInformation(
            number.strip(),
            title.strip(),
            f"Drawing sheet {number.strip()}",
            template["drawing"],
            discipline.strip(),
            None,
            None,
            revision.strip(),
        )
        # IfcDocumentReference XOR: Name and ReferencedDocument cannot both be set.
        reference: Any = model.createIfcDocumentReference(
            Location=template["drawing"],
            Identification=template_id,
            ReferencedDocument=document,
        )
        model.createIfcRelAssociatesDocument(
            ifcopenshell.guid.new(), None, None, None, [annotation], reference
        )
        cls._write_pset(
            model,
            annotation,
            DrawingSheetContract.SHEET_PSET,
            {
                "PaperSize": template["paper_size"],
                "Discipline": discipline.strip(),
                "Scale": scale.strip(),
                "SheetNumber": number.strip(),
                "TemplateId": template_id,
                "Revision": revision.strip(),
            },
        )
        cls._write_pset(model, annotation, DrawingSheetContract.TITLE_BLOCK_PSET, values)

        directory: Path = federated_directory(project_path)
        if check_federated_directory_ready(project_path=str(project_path)) != 0 and create_federated_directory(
            project_path=str(project_path)
        ) != 0:
            raise RuntimeError(
                f"The federation directory {directory} of {project_path.name} is not there and could not be made."
            )
        target: Path = directory / f"{guid}.ifc"
        pending: Path = target.with_name(target.name + ".tmp")
        try:
            model.write(str(pending))
            IfcFileValidation.check(pending)
            pending.replace(target)
        finally:
            pending.unlink(missing_ok=True)

        entry: Dict[str, Any] = {
            "guid": guid,
            "name": title.strip(),
            "number": number.strip(),
            "template": template_id,
            "file": target.resolve().relative_to(project_path.resolve()).as_posix(),
            "generated_dxf": None,
        }
        DrawingSheetIndex.add(project_path, entry)
        return cls.inspect(project_path, guid)

    @classmethod
    def inspect(cls, project_path: Path, guid: str) -> Dict[str, Any]:
        entry: Dict[str, Any] = DrawingSheetIndex.get(project_path, guid)
        model, annotation = cls._open(project_path, entry)
        return {
            **entry,
            "discipline": cls._pset_value(annotation, DrawingSheetContract.SHEET_PSET, "Discipline"),
            "revision": cls._pset_value(annotation, DrawingSheetContract.SHEET_PSET, "Revision"),
            "scale": cls._pset_value(annotation, DrawingSheetContract.SHEET_PSET, "Scale"),
            "paper_size": cls._pset_value(annotation, DrawingSheetContract.SHEET_PSET, "PaperSize"),
            "title_block": cls._pset_values(annotation, DrawingSheetContract.TITLE_BLOCK_PSET),
            "ifc_class": str(annotation.is_a()),
        }

    @classmethod
    def update(cls, project_path: Path, guid: str, changes: Dict[str, Any]) -> Dict[str, Any]:
        if not changes:
            raise ValueError("The sheet update names no field.")
        entry: Dict[str, Any] = DrawingSheetIndex.get(project_path, guid)
        path: Path = project_path / entry["file"]
        import ifcopenshell

        model: Any = ifcopenshell.open(str(path))
        annotation: Any = model.by_guid(guid)
        allowed_sheet = {
            "title": "Name",
            "number": "SheetNumber",
            "discipline": "Discipline",
            "revision": "Revision",
            "scale": "Scale",
        }
        title_block: Dict[str, str] = cls._pset_values(annotation, DrawingSheetContract.TITLE_BLOCK_PSET)
        sheet_values: Dict[str, str] = cls._pset_values(annotation, DrawingSheetContract.SHEET_PSET)

        unknown: List[str] = []
        for key, value in changes.items():
            text: str = "" if value is None else str(value)
            if key in allowed_sheet:
                if key == "title":
                    if not text.strip():
                        raise ValueError("A sheet title cannot be empty.")
                    annotation.Name = text.strip()
                    entry["name"] = text.strip()
                elif key == "number":
                    if not text.strip():
                        raise ValueError("A sheet number cannot be empty.")
                    annotation.Description = text.strip()
                    sheet_values["SheetNumber"] = text.strip()
                    entry["number"] = text.strip()
                    if "SHEET" in title_block:
                        title_block["SHEET"] = text.strip()
                else:
                    if not text.strip():
                        raise ValueError(f"The sheet field {key} cannot be empty.")
                    sheet_values[allowed_sheet[key]] = text.strip()
                    mapped = {"discipline": None, "revision": "REVISION", "scale": "SCALE"}[key]
                    if mapped and mapped in title_block:
                        title_block[mapped] = text.strip()
            elif key in title_block or key == "title_block":
                if key == "title_block":
                    if not isinstance(value, dict):
                        raise ValueError("title_block takes an object of tag and value.")
                    for tag, field_value in value.items():
                        if tag not in title_block:
                            raise ValueError(f"The sheet has no title block field {tag}.")
                        title_block[tag] = "" if field_value is None else str(field_value)
                else:
                    title_block[key] = text
            else:
                unknown.append(key)
        if unknown:
            raise ValueError(f"The sheet declares no field {unknown}.")

        cls._replace_pset(model, annotation, DrawingSheetContract.SHEET_PSET, sheet_values)
        cls._replace_pset(model, annotation, DrawingSheetContract.TITLE_BLOCK_PSET, title_block)
        documents = [
            rel.RelatingDocument
            for rel in model.by_type("IfcRelAssociatesDocument")
            if annotation in rel.RelatedObjects
        ]
        if len(documents) != 1:
            raise LookupError(f"The sheet {guid} has {len(documents)} document association, and it has one.")
        relating = documents[0]
        document = relating.ReferencedDocument if relating.is_a("IfcDocumentReference") else relating
        if document is None or not document.is_a("IfcDocumentInformation"):
            raise LookupError(f"The sheet {guid} has no IfcDocumentInformation.")
        document.Identification = entry["number"]
        document.Name = entry["name"]
        document.Revision = sheet_values.get("Revision")
        document.Purpose = sheet_values.get("Discipline")

        pending: Path = path.with_name(path.name + ".tmp")
        try:
            model.write(str(pending))
            IfcFileValidation.check(pending)
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)
        DrawingSheetIndex.add(project_path, entry)
        return cls.inspect(project_path, guid)

    @classmethod
    def generate(cls, project_path: Path, guid: str, output: Optional[Path] = None) -> Dict[str, Any]:
        sheet: Dict[str, Any] = cls.inspect(project_path, guid)
        template: Dict[str, Any] = SheetTemplateStore.get(project_path, sheet["template"])
        source: Path = project_path / template["drawing"]
        destination: Path
        if output is None:
            destination = (
                project_path
                / ProjectContract.DATASET_NAME
                / ProjectContract.PAYLOAD_DIRECTORY_NAME
                / ProjectContract.CACHE_DIRECTORY_NAME
                / DrawingSheetContract.GENERATED_DIRECTORY
                / f"{guid}.dxf"
            )
        else:
            destination = output if output.is_absolute() else project_path / output
        SheetTemplateDxf.generate(source, destination, sheet["title_block"])
        relative: str = destination.resolve().relative_to(project_path.resolve()).as_posix()
        entry: Dict[str, Any] = DrawingSheetIndex.get(project_path, guid)
        entry["generated_dxf"] = relative
        DrawingSheetIndex.add(project_path, entry)
        sheet["generated_dxf"] = relative
        return sheet

    @classmethod
    def _open(cls, project_path: Path, entry: Dict[str, Any]) -> Any:
        import ifcopenshell

        path: Path = project_path / entry["file"]
        if not path.is_file():
            raise FileNotFoundError(f"The federated file of the sheet {entry['guid']} is not in the project: {path}")
        model: Any = ifcopenshell.open(str(path))
        return model, model.by_guid(entry["guid"])

    @staticmethod
    def _write_pset(model: Any, product: Any, name: str, values: Dict[str, str]) -> None:
        import ifcopenshell.guid

        properties: List[Any] = [
            model.createIfcPropertySingleValue(key, None, model.create_entity("IfcLabel", value), None)
            for key, value in values.items()
        ]
        pset: Any = model.createIfcPropertySet(ifcopenshell.guid.new(), None, name, None, properties)
        model.createIfcRelDefinesByProperties(ifcopenshell.guid.new(), None, None, None, [product], pset)

    @classmethod
    def _replace_pset(cls, model: Any, product: Any, name: str, values: Dict[str, str]) -> None:
        for rel in list(model.by_type("IfcRelDefinesByProperties")):
            definition = rel.RelatingPropertyDefinition
            if product in rel.RelatedObjects and definition.is_a("IfcPropertySet") and definition.Name == name:
                model.remove(rel)
                for prop in list(definition.HasProperties or []):
                    model.remove(prop)
                model.remove(definition)
        cls._write_pset(model, product, name, values)

    @staticmethod
    def _pset_values(product: Any, name: str) -> Dict[str, str]:
        values: Dict[str, str] = {}
        for rel in product.IsDefinedBy or []:
            definition = rel.RelatingPropertyDefinition
            if not definition.is_a("IfcPropertySet") or definition.Name != name:
                continue
            for prop in definition.HasProperties or []:
                if prop.is_a("IfcPropertySingleValue") and prop.NominalValue is not None:
                    values[prop.Name] = str(prop.NominalValue.wrappedValue)
        return values

    @classmethod
    def _pset_value(cls, product: Any, pset: str, name: str) -> str:
        values: Dict[str, str] = cls._pset_values(product, pset)
        if name not in values:
            raise LookupError(f"The sheet has no {pset}.{name}.")
        return values[name]
