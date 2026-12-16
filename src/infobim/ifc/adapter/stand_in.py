import uuid
from typing import Any, ClassVar, Dict, List

from infobim.ifc.adapter.element_copy import IfcElementCopy
from infobim.ifc.adapter.original_reference import IfcOriginalFile, IfcOriginalReference


class IfcStandIn:
    """
    The entity that stands in, in the copy of an element, for another element of the original that the copy is related to.

    The copy is alone in its file, so what it was related to is not there. The stand-in is the proxy that points to it: its
    GlobalId is made from the GlobalIds of the element and of the one it stands in for, its Tag is ``refersTo#<GlobalId of
    the element it stands in for>``, and it carries the reference to the original that ``IfcOriginalReference`` makes (the
    IFC file, the GlobalId, the name, the description and the class). A relationship that requires its other side to be of a
    class a proxy is not (a storey, an opening, a port) is given a stand-in of the class of the original, with the same
    marks, in the attribute of the class that holds them: the Tag when it has one, else the ObjectType, and with the attributes
    its class requires, as the original has them (a predefined type, for one). A stand-in made once in a file is the one every
    relationship of the element to that element uses.
    """

    PROXY: ClassVar[str] = "IfcBuildingElementProxy"
    POINTER: ClassVar[str] = "refersTo#"

    @classmethod
    def guid(cls, element_guid: str, other_guid: str) -> str:
        import ifcopenshell.guid

        return ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, f"urn:infobim:stand-in/{element_guid}/{other_guid}").hex)

    @classmethod
    def get(cls, model: Any, element: Any, other: Any, origin: IfcOriginalFile, same_class: bool = False) -> Any:
        """
        The stand-in in the model for the other element, made if the model has none: a proxy, or, with ``same_class``, an
        entity of the class of the original.

        Raises:
            ValueError: the model has a stand-in for the element that is of another class than the one this asks for.
        """
        expected: str = str(other.is_a()) if same_class else cls.PROXY
        global_id: str = cls.guid(str(element.GlobalId), str(other.GlobalId))
        try:
            existing: Any = model.by_guid(global_id)
        except RuntimeError:
            existing = None
        if existing is not None:
            if existing.is_a() != expected:
                raise ValueError(
                    f"The copy of {element.GlobalId} has a stand-in for {other.GlobalId} that is an {existing.is_a()}, "
                    f"and a relationship of it asks for an {expected}."
                )
            return existing

        import ifcopenshell.ifcopenshell_wrapper

        declaration: Any = ifcopenshell.ifcopenshell_wrapper.schema_by_name(str(model.schema_identifier)).declaration_by_name(expected)
        names: set = {attribute.name() for attribute in declaration.all_attributes()}
        pointer: str = "Tag" if "Tag" in names else "ObjectType"
        values: Dict[str, Any] = {}
        if same_class:
            for attribute in declaration.all_attributes():
                name: str = attribute.name()
                if attribute.optional() or name in ("GlobalId", pointer):
                    continue
                value: Any = getattr(other, name)
                if value is None or IfcElementCopy.is_reference(value):
                    raise ValueError(f"The {expected} {other.GlobalId} has no {name} a stand-in of it can take: it is required, and it is not a value.")
                values[name] = IfcElementCopy.plain(model, value)
        marks: Dict[str, Any] = {"GlobalId": global_id, pointer: f"{cls.POINTER}{other.GlobalId}"}
        if "Name" in names:
            # The schema requires a name for some of the classes; the stand-in is named by what it points to.
            marks["Name"] = f"{cls.POINTER}{other.GlobalId}"
        stand_in: Any = model.create_entity(expected, **{**values, **marks})
        if stand_in.is_a("IfcSpatialStructureElement"):
            cls._decompose(model, stand_in, element, other, origin)
        if stand_in.is_a("IfcOpeningElement"):
            cls._void(model, stand_in, element, other, origin)
        IfcOriginalReference.create(model, stand_in, other, origin)

        return stand_in

    @classmethod
    def contain(cls, model: Any, stand_in: Any, element: Any, other: Any, origin: IfcOriginalFile) -> None:
        """
        Contain the stand-in for the other element in the stand-in of the spatial structure element that contains the original, so that
        what is related to the other element tells where it is by it: an opening is in no spatial structure element, and is where the
        element it voids is. The stand-in is contained once; an original contained in none leaves the stand-in as it is.

        Raises:
            ValueError: the original is contained in more than one spatial structure element.
        """
        import ifcopenshell.guid

        containers: List[Any] = [relation.RelatingStructure for relation in (other.ContainedInStructure or [])]
        if len(containers) > 1:
            raise ValueError(f"The {other.is_a()} {other.GlobalId} is contained in {len(containers)} spatial structure elements, and it is in one.")
        if not containers or stand_in.ContainedInStructure:
            return
        model.create_entity(
            "IfcRelContainedInSpatialStructure",
            GlobalId=ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, f"urn:infobim:stand-in-containment/{element.GlobalId}/{other.GlobalId}").hex),
            RelatingStructure=cls.get(model, element, containers[0], origin, same_class=True),
            RelatedElements=[stand_in],
        )

    @classmethod
    def _decompose(cls, model: Any, stand_in: Any, element: Any, other: Any, origin: IfcOriginalFile) -> None:
        """
        A spatial structure element has to be decomposed by the project or by another spatial structure element: the stand-in
        is decomposed by a stand-in of the one that decomposes the original (a space by its storey, a storey by its building,
        a building by its site), so the copy has the spatial hierarchy it is in; one the project decomposes, or that is
        decomposed by nothing that is a spatial structure element, is decomposed by the project.
        """
        import ifcopenshell.guid

        parents: List[Any] = [
            relation.RelatingObject
            for relation in (other.Decomposes or [])
            if relation.is_a("IfcRelAggregates") and relation.RelatingObject.is_a("IfcSpatialStructureElement")
        ]
        if len(parents) > 1:
            raise ValueError(f"The {other.is_a()} {other.GlobalId} is decomposed by {len(parents)} spatial structure elements, and it is by one.")
        if parents:
            whole: Any = cls.get(model, element, parents[0], origin, same_class=True)
        else:
            projects: List[Any] = list(model.by_type("IfcProject"))
            if len(projects) != 1:
                raise LookupError(f"The model of the copy has {len(projects)} IfcProject, and a stand-in of a spatial element is decomposed by exactly one.")
            whole = projects[0]
        model.create_entity(
            "IfcRelAggregates",
            GlobalId=ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, f"urn:infobim:stand-in-aggregate/{element.GlobalId}/{other.GlobalId}").hex),
            RelatingObject=whole,
            RelatedObjects=[stand_in],
        )

    @classmethod
    def _void(cls, model: Any, stand_in: Any, element: Any, other: Any, origin: IfcOriginalFile) -> None:
        """An opening has to void an element: the stand-in of an opening voids the stand-in of the element the original opening voids."""
        import ifcopenshell.guid

        voids: List[Any] = list(other.VoidsElements or [])
        if len(voids) != 1:
            raise ValueError(f"The IfcOpeningElement {other.GlobalId} voids {len(voids)} elements, and it has to void exactly one.")
        voided: Any = voids[0].RelatingBuildingElement
        if str(voided.GlobalId) == str(element.GlobalId):
            # The element itself is the one the opening voids: the relationship that asked for the stand-in makes that void.
            return
        model.create_entity(
            "IfcRelVoidsElement",
            GlobalId=ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, f"urn:infobim:stand-in-void/{element.GlobalId}/{other.GlobalId}").hex),
            RelatingBuildingElement=cls.get(model, element, voided, origin),
            RelatedOpeningElement=stand_in,
        )
