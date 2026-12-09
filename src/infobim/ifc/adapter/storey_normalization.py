import uuid
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from infobim.ifc.adapter.element_copy import IfcElementCopy
from infobim.ifc.adapter.element_reference import IfcElementReferenceCopy
from infobim.ifc.adapter.file_validation import IfcFileValidation
from infobim.ifc.adapter.original_reference import IfcOriginalFile, IfcOriginalReference
from infobim.ifc.adapter.project_contexts import IfcProjectContexts
from infobim.ifc.adapter.stand_in import IfcStandIn
from infobim.ifc.adapter.storey_geometry import IfcStoreyGeometry
from infobim.ifc.adapter.storey_index import IfcStoreyIndex
from infobim.ifc.adapter.triple_model import IfcModelFromTriples


class IfcStoreyNormalization:
    """
    The storeys the copy of an element is in, made the ones of the federation.

    The copy has, for each storey of the original it is related to, a stand-in that points to it. A storey of the
    federation is a file of the federation directory named by the GlobalId of the storey, with the storey alone, under the
    IfcProject. For each stand-in, in this order:

    1. the federation has a file for the GlobalId of the storey of the original: the stand-in points to it;
    2. the index of the federation (``IfcStoreyIndex``) has a storey at the same height whose footprint covers more than half of the one of the storey of the
       original: the stand-in points to that one. Heights are the Z of the placement in the world, in metres, and have to be exactly
       equal, and the footprints are the bounding boxes in plan (X and Y) of the geometry of the storeys' own representation; a
       storey without placement or without representation has nothing to compare, and does not coincide;
    3. none of that: the storey of the original is imported, to a file of its own, and the stand-in points to it.

    To point is to give the stand-in the GlobalId of the storey in its mark (and in its name), and make its reference the
    one to the file of the federation.
    """

    COVERAGE: ClassVar[float] = 0.5

    @classmethod
    def normalize(cls, project_path: Path, source: Any, federated: Any, directory: Path, origin: IfcOriginalFile) -> List[Dict[str, str]]:
        """Normalize every storey stand-in of the federated model; returns, for each, what it was and how it was resolved."""
        done: List[Dict[str, str]] = []
        for stand_in in federated.by_type("IfcBuildingStorey"):
            mark: Optional[str] = stand_in.ObjectType
            if mark is None or not mark.startswith(IfcStandIn.POINTER):
                continue
            original: Any = source.by_guid(mark[len(IfcStandIn.POINTER):])
            target, how = cls._resolve(project_path, source, original, directory, origin)
            cls._point(federated, stand_in, target, directory, project_path)
            done.append({"original": str(original.GlobalId), "storey": target["GlobalId"], "name": str(target["Name"] or ""), "how": how})

        return done

    @classmethod
    def _resolve(cls, project_path: Path, source: Any, original: Any, directory: Path, origin: IfcOriginalFile) -> Tuple[Dict[str, Any], str]:
        import ifcopenshell

        own: Path = directory / f"{original.GlobalId}.ifc"
        if own.is_file():
            model: Any = ifcopenshell.open(str(own))
            storey: Any = cls._storey(model, str(original.GlobalId))
            if not IfcStoreyIndex.has(project_path, str(original.GlobalId)):
                cls._index(project_path, storey, own)
            return cls._info(storey), "federated"

        matched: Optional[Dict[str, Any]] = cls._coincident(project_path, original)
        if matched is not None:
            return matched, "coincident"

        return cls._import(project_path, source, original, directory, origin), "imported"

    @classmethod
    def _info(cls, storey: Any) -> Dict[str, Any]:
        """What the stand-in needs of the storey, taken while the file of the storey is open."""
        return {"GlobalId": str(storey.GlobalId), "Name": storey.Name, "Description": storey.Description}

    @classmethod
    def _storey(cls, model: Any, guid: str) -> Any:
        storeys: List[Any] = [storey for storey in model.by_type("IfcBuildingStorey") if storey.GlobalId == guid]
        if len(storeys) != 1:
            raise LookupError(f"The federation file {guid}.ifc has {len(storeys)} IfcBuildingStorey with that GlobalId, and it has to have exactly one.")

        return storeys[0]

    @classmethod
    def _coincident(cls, project_path: Path, original: Any) -> Optional[Dict[str, Any]]:
        height: Optional[float] = IfcStoreyGeometry.elevation(original)
        footprint: Any = IfcStoreyGeometry.footprint(original)
        if height is None or footprint is None:
            return None
        area: float = IfcStoreyGeometry.area(footprint)
        best: Optional[Dict[str, Any]] = None
        best_share: float = cls.COVERAGE
        for entry in IfcStoreyIndex.read(project_path):
            if entry["elevation"] is None or entry["footprint"] is None or entry["elevation"] != height or area <= 0:
                continue
            share: float = IfcStoreyGeometry.overlap(footprint, IfcStoreyGeometry.rectangle(entry["footprint"])) / area
            if share > best_share:
                best, best_share = {"GlobalId": entry["guid"], "Name": entry["name"], "Description": cls._description(project_path, entry)}, share

        return best

    @classmethod
    def _description(cls, project_path: Path, entry: Dict[str, Any]) -> Any:
        import ifcopenshell

        model: Any = ifcopenshell.open(str(project_path / entry["file"]))

        return cls._storey(model, entry["guid"]).Description

    @classmethod
    def _index(cls, project_path: Path, storey: Any, path: Path) -> None:
        """Index the storey of the file, which is open."""
        footprint: Any = IfcStoreyGeometry.footprint(storey)
        IfcStoreyIndex.add(
            project_path,
            str(storey.GlobalId),
            storey.Name,
            path.resolve().relative_to(project_path.resolve()).as_posix(),
            IfcStoreyGeometry.elevation(storey),
            None if footprint is None else IfcStoreyGeometry.box(footprint),
        )

    @classmethod
    def _import(cls, project_path: Path, source: Any, original: Any, directory: Path, origin: IfcOriginalFile) -> Dict[str, Any]:
        guid: str = str(original.GlobalId)
        model: Any = IfcModelFromTriples().create(project_path, str(source.schema_identifier))
        copy: Any = IfcElementCopy.copy(original, model)[0]
        for attribute in ("OwnerHistory", "ObjectPlacement", "Representation"):
            IfcElementReferenceCopy.copy(original, model, copy, attribute)
        IfcProjectContexts.register(model)
        projects: List[Any] = list(model.by_type("IfcProject"))
        if len(projects) != 1:
            raise LookupError(f"The model of the storey has {len(projects)} IfcProject, and the storey is decomposed by exactly one.")
        import ifcopenshell.guid

        model.create_entity(
            "IfcRelAggregates",
            GlobalId=ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, f"urn:infobim:storey-aggregate/{guid}").hex),
            RelatingObject=projects[0],
            RelatedObjects=[copy],
        )
        IfcOriginalReference.create(model, copy, original, origin)
        target: Path = directory / f"{guid}.ifc"
        model.write(str(target))
        IfcFileValidation.check(target)

        import ifcopenshell

        saved: Any = ifcopenshell.open(str(target))
        storey: Any = cls._storey(saved, guid)
        cls._index(project_path, storey, target)

        return cls._info(storey)

    @classmethod
    def _point(cls, federated: Any, stand_in: Any, target: Dict[str, Any], directory: Path, project_path: Path) -> None:
        """Make the stand-in point to the storey of the federation."""
        pointer: str = f"{IfcStandIn.POINTER}{target['GlobalId']}"
        stand_in.ObjectType = pointer
        stand_in.Name = pointer
        references: List[Any] = [
            relation.RelatingDocument
            for relation in (stand_in.HasAssociations or [])
            if relation.is_a("IfcRelAssociatesDocument") and relation.RelatingDocument.is_a("IfcDocumentReference")
        ]
        if len(references) != 1:
            raise LookupError(f"The stand-in {stand_in.GlobalId} has {len(references)} references to a document, and it has exactly one that points to the storey.")
        reference: Any = references[0]
        file: IfcOriginalFile = IfcOriginalFile.of(project_path, directory / f"{target['GlobalId']}.ifc")
        reference.Location = file.location
        checksums: List[Any] = [
            resource
            for relation in (reference.ExternalReferenceForResources or [])
            for resource in relation.RelatedResourceObjects
            if resource.is_a("IfcPropertySingleValue") and resource.Name == IfcOriginalReference.SHA256_PROPERTY
        ]
        if len(checksums) != 1:
            raise LookupError(f"The reference of the stand-in {stand_in.GlobalId} has {len(checksums)} {IfcOriginalReference.SHA256_PROPERTY}, and it has exactly one.")
        checksums[0].NominalValue = federated.create_entity("IfcLabel", file.sha256)
        reference.Identification = target["GlobalId"]
        reference.Name = target["Name"]
        reference.Description = target["Description"]
