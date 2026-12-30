import hashlib
import json
import uuid
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from infobim.ifc.adapter.original_reference import IfcOriginalFile, IfcOriginalReference
from infobim.ifc.adapter.stand_in import IfcStandIn


def ifcopenshell_entity() -> Any:
    import ifcopenshell

    return ifcopenshell.entity_instance


class IfcFederatedMerge:
    """
    The IFC files of federated elements joined in one IFC file.

    Each source is the file of one federated element: the element, and the stand-ins, which are pointers to the original
    elements it is related to. The joined file has one IfcProject, the first one's, with the units of it, and the representation
    contexts of all of them, the ones that are the same (by their type, identifier and target view) as one. Every element is
    copied. A stand-in whose original is an element that is among the sources is not copied: what was related to it is related
    to that element, which is what the join is for. A stand-in whose original is not among them is copied once, however many of
    the sources have it, so a storey the elements are in is one storey. The relationships that decompose a structure or contain
    in it are one per structure, joined.
    """

    #: The version of the joining: a change of what the join does is a change of the signature, so the joins made before are made again.
    VERSION: ClassVar[int] = 2
    SOURCE_RELATIONSHIP_NAME: ClassVar[str] = "Source"

    @classmethod
    def signature(cls, project_path: Path, sources: List[Tuple[Path, str]]) -> str:
        """
        What tells that the join of these sources is the one that was made: the SHA-256 of the GlobalId and the hash of the file of each
        element, in the order of the GlobalIds, with the version of the joining, cut to 16 hexadecimal digits so that the name it makes
        is as long for ten elements as for ten thousand.
        """
        pairs: List[List[str]] = sorted([guid, IfcOriginalFile.of(project_path, path).sha256] for path, guid in sources)
        return hashlib.sha256(json.dumps([cls.VERSION, pairs]).encode("utf-8")).hexdigest()[:16]

    @classmethod
    def merge(cls, project_path: Path, sources: List[Tuple[Path, str]], target_path: Path) -> None:
        """
        Write the file that joins the sources, each a file and the GlobalId of the federated element in it. The project has the
        reference to each file it was made of, with its hash, so that the file says what it is the join of.

        Raises:
            ValueError: there is no source, or the sources are of different schemas or have different units.
            LookupError: a source has no element with its GlobalId.
        """
        import ifcopenshell
        import ifcopenshell.util.schema
        import ifcopenshell.util.unit

        if not sources:
            raise ValueError("There is nothing to join: no file of an element was given.")
        files: List[Any] = [ifcopenshell.open(str(path)) for path, _ in sources]
        schema: str = str(files[0].schema_identifier)
        for (path, _), file in zip(sources, files):
            if str(file.schema_identifier) != schema:
                raise ValueError(f"The file {path.name} is {file.schema_identifier} and the first is {schema}: they are not joined.")
        scale: float = ifcopenshell.util.unit.calculate_unit_scale(files[0])
        for (path, _), file in zip(sources, files):
            if abs(ifcopenshell.util.unit.calculate_unit_scale(file) - scale) > 1e-12:
                raise ValueError(f"The file {path.name} has other length units than {sources[0][0].name}: they are not joined.")

        target: Any = ifcopenshell.file(schema=schema)
        migrators: List[Any] = [ifcopenshell.util.schema.Migrator() for _ in files]
        project: Optional[Any] = None
        contexts: Dict[Tuple[Any, ...], int] = {}
        applications: Dict[Tuple[Any, ...], int] = {}

        for file, migrator in zip(files, migrators):
            cls._reuse_applications(file, migrator, applications)
            projects: List[Any] = list(file.by_type("IfcProject"))
            if len(projects) != 1:
                raise LookupError(f"A file to join has {len(projects)} IfcProject, and it has one.")
            if project is None:
                project = migrator.migrate(projects[0], target)
            else:
                migrator.migrated_ids[projects[0].id()] = project.id()
            for context in sorted(file.by_type("IfcGeometricRepresentationContext"), key=lambda found: found.is_a("IfcGeometricRepresentationSubContext")):
                key: Tuple[Any, ...] = (
                    context.is_a(),
                    context.ContextType,
                    context.ContextIdentifier,
                    getattr(context, "TargetView", None),
                    context.CoordinateSpaceDimension,
                )
                if key in contexts:
                    migrator.migrated_ids[context.id()] = contexts[key]
                    continue
                copied: Any = migrator.migrate(context, target)
                contexts[key] = copied.id()
                if not context.is_a("IfcGeometricRepresentationSubContext") and copied not in (project.RepresentationContexts or ()):
                    project.RepresentationContexts = (*(project.RepresentationContexts or ()), copied)
            cls._remember_applications(target, applications)

        elements: Dict[str, int] = {}
        for (path, guid), file, migrator in zip(sources, files, migrators):
            cls._reuse_applications(file, migrator, applications)
            try:
                element: Any = file.by_guid(guid)
            except RuntimeError as error:
                raise LookupError(f"The file {path.name} has no element with the GlobalId {guid}.") from error
            elements[guid] = migrator.migrate(element, target).id()
            cls._remember_applications(target, applications)

        stand_ins: Dict[Tuple[str, str], int] = {}
        replaced: List[set] = []
        for (_, guid), file, migrator in zip(sources, files, migrators):
            gone: set = set()
            for entity in file.by_type("IfcProduct"):
                pointed: Optional[str] = cls._original_guid(entity)
                if pointed is None or entity.id() in migrator.migrated_ids:
                    continue
                if pointed in elements:
                    migrator.migrated_ids[entity.id()] = elements[pointed]
                    gone.add(entity.id())
                    continue
                key: Tuple[str, str] = (str(entity.is_a()), pointed)
                if key in stand_ins:
                    migrator.migrated_ids[entity.id()] = stand_ins[key]
                    gone.add(entity.id())
                    continue
                stand_ins[key] = migrator.migrate(entity, target).id()
            replaced.append(gone)

        for file, migrator, gone in zip(files, migrators, replaced):
            cls._reuse_applications(file, migrator, applications)
            for root in file.by_type("IfcRoot"):
                if root.id() in migrator.migrated_ids:
                    continue
                # What says that a stand-in that was replaced is a copy of an original is already said by what it was replaced by.
                related: Any = None
                if root.is_a("IfcRelAssociatesDocument"):
                    related = root.RelatedObjects
                elif root.is_a("IfcExternalReferenceRelationship"):
                    related = root.RelatedResourceObjects
                if related and all(found.id() in gone for found in related):
                    continue
                migrator.migrate(root, target)
            cls._remember_applications(target, applications)

        cls._join_relationships(target, "IfcRelAggregates", "RelatingObject", "RelatedObjects")
        cls._join_relationships(target, "IfcRelContainedInSpatialStructure", "RelatingStructure", "RelatedElements")
        cls._reference_sources(target, project, project_path, sources)
        cls._remove_repeated_relationships(target)
        cls._name_stand_ins(target)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target.write(str(target_path))

    @classmethod
    def _application_key(cls, application: Any) -> Tuple[Any, ...]:
        return (application.ApplicationIdentifier, application.ApplicationFullName, application.Version)

    @classmethod
    def _reuse_applications(cls, file: Any, migrator: Any, applications: Dict[Tuple[Any, ...], int]) -> None:
        """Point a later file's IfcApplication at the one already joined, when the schema would call them the same."""
        for application in file.by_type("IfcApplication"):
            key = cls._application_key(application)
            if key in applications:
                migrator.migrated_ids[application.id()] = applications[key]

    @classmethod
    def _remember_applications(cls, model: Any, applications: Dict[Tuple[Any, ...], int]) -> None:
        for application in model.by_type("IfcApplication"):
            applications[cls._application_key(application)] = application.id()

    @classmethod
    def _reference_sources(cls, model: Any, project: Any, project_path: Path, sources: List[Tuple[Path, str]]) -> None:
        """Say, in the project, which file each element was joined from: its path, the GlobalId of the element and the hash of the file."""
        import ifcopenshell.guid

        for path, guid in sources:
            origin: IfcOriginalFile = IfcOriginalFile.of(project_path, path)
            reference: Any = model.create_entity("IfcDocumentReference", Location=origin.location, Identification=guid, Name="Federated element")
            model.create_entity(
                "IfcExternalReferenceRelationship",
                Name=cls.SOURCE_RELATIONSHIP_NAME,
                RelatingReference=reference,
                RelatedResourceObjects=[
                    model.create_entity(
                        "IfcPropertySingleValue",
                        Name=IfcOriginalReference.SHA256_PROPERTY,
                        NominalValue=model.create_entity("IfcLabel", origin.sha256),
                    )
                ],
            )
            model.create_entity(
                "IfcRelAssociatesDocument",
                GlobalId=ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, f"urn:infobim:merge-source/{guid}").hex),
                RelatedObjects=[project],
                RelatingDocument=reference,
            )

    @classmethod
    def _remove_repeated_relationships(cls, model: Any) -> None:
        """Keep once each relationship, other than the ones that are joined, that has the same class and relates the same entities in the same way."""
        seen: set = set()
        for relationship in list(model.by_type("IfcRelationship")):
            if relationship.is_a("IfcRelAggregates") or relationship.is_a("IfcRelContainedInSpatialStructure"):
                continue
            values: List[Any] = []
            for position in range(4, len(relationship)):
                value: Any = relationship[position]
                if isinstance(value, ifcopenshell_entity()):
                    values.append(value.id())
                elif isinstance(value, tuple):
                    items: List[Any] = [item.id() if isinstance(item, ifcopenshell_entity()) else item for item in value]
                    values.append(frozenset(items) if all(isinstance(item, int) for item in items) else tuple(items))
                else:
                    values.append(value)
            key: Tuple[Any, ...] = (relationship.is_a(), *values)
            if key in seen:
                model.remove(relationship)
            else:
                seen.add(key)

    @classmethod
    def _name_stand_ins(cls, model: Any) -> None:
        """Name each stand-in that remains by the name of the original it points to, which its reference to the original says."""
        for product in model.by_type("IfcProduct"):
            if cls._original_guid(product) is None:
                continue
            for association in product.HasAssociations or []:
                if association.is_a("IfcRelAssociatesDocument") and association.RelatingDocument.is_a("IfcDocumentReference"):
                    name: Any = association.RelatingDocument.Name
                    if name:
                        product.Name = name
                        break

    @classmethod
    def _original_guid(cls, entity: Any) -> Optional[str]:
        """The GlobalId of the original the entity is a stand-in of, or None when it is not a stand-in."""
        name: Any = getattr(entity, "Name", None)
        if isinstance(name, str) and name.startswith(IfcStandIn.POINTER):
            return name[len(IfcStandIn.POINTER):]
        return None

    @classmethod
    def _join_relationships(cls, model: Any, ifc_class: str, whole: str, parts: str) -> None:
        """Make one relationship of the class for each whole, with all the parts the relationships of it had, each once."""
        first: Dict[int, Any] = {}
        for relationship in list(model.by_type(ifc_class)):
            owner: int = getattr(relationship, whole).id()
            if owner not in first:
                first[owner] = relationship
                continue
            joined: List[Any] = list(getattr(first[owner], parts))
            known: set = {part.id() for part in joined}
            for part in getattr(relationship, parts):
                if part.id() not in known:
                    joined.append(part)
                    known.add(part.id())
            setattr(first[owner], parts, joined)
            model.remove(relationship)
