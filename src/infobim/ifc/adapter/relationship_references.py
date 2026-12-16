import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

from infobim.ifc.adapter.element_copy import IfcElementCopy
from infobim.ifc.adapter.original_reference import IfcOriginalFile
from infobim.ifc.adapter.stand_in import IfcStandIn


def _guid(*parts: str) -> str:
    import ifcopenshell.guid

    return ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, "urn:infobim:" + "/".join(parts)).hex)


def _scalars(model: Any, relation: Any, leave: Tuple[str, ...]) -> Dict[str, Any]:
    """The attributes of a relationship that are not references, but the ones left: the name, the description, and what the kind of relationship says."""
    values: Dict[str, Any] = {}
    for name, value in relation.get_info(include_identifier=False, recursive=False).items():
        if name in ("type", "GlobalId") or name in leave or value is None or IfcElementCopy.is_reference(value):
            continue
        values[name] = IfcElementCopy.plain(model, value)

    return values


@dataclass(frozen=True)
class RelationSpec:
    """
    One way an element takes part in a kind of relationship with other objects.

    ``inverse`` is the attribute of the element that lists the relationships, ``self_attribute`` the attribute of the
    relationship that holds the element and ``other_attribute`` the one that holds the objects on the other side, each
    one a list when ``self_many`` or ``other_many`` says so. With ``same_class`` the other side is stood in for by an
    entity of its own class, because the relationship does not take a proxy there.
    """

    relation: str
    inverse: str
    self_attribute: str
    other_attribute: str
    self_many: bool
    other_many: bool
    same_class: bool = False
    #: The other side, when it is an IfcProject, is the one the model of the copy has, not a stand-in for the one of the original.
    reuse_project: bool = False
    #: Only the relationships whose other side is of this class (or a subclass) are kept; empty keeps all of them.
    other_class: str = ""
    #: The stand-in for the other side is contained in the stand-in of the spatial structure element the original is in, so that the copy is where the other side is (an opening is where the element it voids is).
    locate: bool = False


@dataclass(frozen=True)
class AssociationSpec:
    """A kind of IfcRelAssociates the element has, and the attribute of it that holds what the element is associated to."""

    relation: str
    relating_attribute: str


@dataclass(frozen=True)
class RelationshipState:
    """
    A state of the machine that keeps one kind of relationship of the element in its copy.

    A relationship to other objects is made again between the copy and stand-ins for them; an association is made
    again between the copy and a copy of what the element is associated to, which is not an object of the model.
    """

    key: str
    objects: Tuple[RelationSpec, ...] = ()
    associations: Tuple[AssociationSpec, ...] = ()

    def keep(self, model: Any, copy: Any, element: Any, origin: IfcOriginalFile) -> List[Dict[str, str]]:
        """Keep the relationships of the kind in the model, for the copy of the element; returns what was kept."""
        kept: List[Dict[str, str]] = []
        for spec in self.objects:
            kept.extend(IfcRelationReferences.keep(model, copy, element, origin, spec))
        for association in self.associations:
            kept.extend(IfcAssociationCopy.keep(model, copy, element, association))

        return kept


class IfcRelationReferences:
    """
    The relationships of an IFC element to other objects, kept in the copy of the element.

    Each relationship the element is in is made again in the model of the copy, between the copy and stand-ins for the
    objects on the other side (see ``IfcStandIn``): of the same class, in the same direction, with the name, the
    description and the other attributes that are not references, and with a GlobalId made from the one it has and the
    one of the element. The other objects the relationship names are not there; only the ones it relates the element to.
    """

    @classmethod
    def keep(cls, model: Any, copy: Any, element: Any, origin: IfcOriginalFile, spec: RelationSpec) -> List[Dict[str, str]]:
        kept: List[Dict[str, str]] = []
        try:
            relations: List[Any] = [relation for relation in list(getattr(element, spec.inverse) or []) if relation.is_a(spec.relation)]
        except AttributeError:
            # The schema of the model has no such relationship for an element, so the element has none.
            return kept

        for relation in relations:
            others: List[Any] = list(getattr(relation, spec.other_attribute)) if spec.other_many else [getattr(relation, spec.other_attribute)]
            if spec.other_class and not all(other.is_a(spec.other_class) for other in others):
                continue
            stand_ins: List[Any] = [cls._other(model, element, other, origin, spec) for other in others]
            if spec.locate:
                for other, stand_in in zip(others, stand_ins):
                    IfcStandIn.contain(model, stand_in, element, other, origin)
            values: Dict[str, Any] = _scalars(model, relation, (spec.self_attribute, spec.other_attribute))
            values["GlobalId"] = _guid(spec.relation, str(relation.GlobalId), str(element.GlobalId))
            values[spec.self_attribute] = [copy] if spec.self_many else copy
            values[spec.other_attribute] = stand_ins if spec.other_many else stand_ins[0]
            model.create_entity(str(relation.is_a()), **values)
            for other in others:
                kept.append({
                    "relation": str(relation.is_a()),
                    "side": spec.inverse,
                    "global_id": str(other.GlobalId),
                    "name": str(other.Name or ""),
                    "ifc_class": str(other.is_a()),
                })

        return kept

    @staticmethod
    def _other(model: Any, element: Any, other: Any, origin: IfcOriginalFile, spec: RelationSpec) -> Any:
        """What stands in the model for the object on the other side: its IfcProject, when the spec says so, else a stand-in."""
        if spec.reuse_project and other.is_a("IfcProject"):
            projects: List[Any] = list(model.by_type("IfcProject"))
            if len(projects) != 1:
                raise LookupError(f"The model of the copy has {len(projects)} IfcProject, and the element is declared by exactly one.")
            return projects[0]

        return IfcStandIn.get(model, element, other, origin, spec.same_class)


class IfcAssociationCopy:
    """
    The IfcRelAssociates relationships of an IFC element, kept in the copy of the element.

    What an element is associated to (a material, a classification, a document…) is not an object of the model and has
    no GlobalId to point to, so it is copied to the model with everything it reaches, and the relationship is made again
    between the copy of the element and the copy of it, with the attributes of the relationship that are not references.
    """

    @classmethod
    def keep(cls, model: Any, copy: Any, element: Any, spec: AssociationSpec) -> List[Dict[str, str]]:
        kept: List[Dict[str, str]] = []
        relations: List[Any] = [relation for relation in list(getattr(element, "HasAssociations", None) or []) if relation.is_a(spec.relation)]
        for relation in relations:
            relating: Any = getattr(relation, spec.relating_attribute)
            values: Dict[str, Any] = _scalars(model, relation, ("RelatedObjects", spec.relating_attribute))
            values["GlobalId"] = _guid(spec.relation, str(relation.GlobalId), str(element.GlobalId))
            values["RelatedObjects"] = [copy]
            values[spec.relating_attribute] = model.add(relating)
            model.create_entity(str(relation.is_a()), **values)
            kept.append({
                "relation": str(relation.is_a()),
                "side": "HasAssociations",
                "name": str(getattr(relating, "Name", None) or ""),
                "ifc_class": str(relating.is_a()),
            })

        return kept


#: The states that keep relationships, in the order of the machine, by the word the state is named with.
RELATIONSHIP_STATES: Tuple[RelationshipState, ...] = (
    RelationshipState("nests", objects=(
        RelationSpec("IfcRelNests", "IsNestedBy", "RelatingObject", "RelatedObjects", False, True),
        RelationSpec("IfcRelNests", "Nests", "RelatedObjects", "RelatingObject", True, False),
    )),
    RelationshipState("containment", objects=(
        RelationSpec("IfcRelContainedInSpatialStructure", "ContainedInStructure", "RelatedElements", "RelatingStructure", True, False, True),
    )),
    RelationshipState("spatial_references", objects=(
        RelationSpec("IfcRelReferencedInSpatialStructure", "ReferencedInStructures", "RelatedElements", "RelatingStructure", True, False, True),
    )),
    RelationshipState("voids", objects=(
        RelationSpec("IfcRelVoidsElement", "HasOpenings", "RelatingBuildingElement", "RelatedOpeningElement", False, False, True),
        RelationSpec("IfcRelVoidsElement", "VoidsElements", "RelatedOpeningElement", "RelatingBuildingElement", False, False, locate=True),
    )),
    RelationshipState("fills", objects=(
        RelationSpec("IfcRelFillsElement", "FillsVoids", "RelatedBuildingElement", "RelatingOpeningElement", False, False, True),
    )),
    RelationshipState("connections", objects=(
        RelationSpec("IfcRelConnectsElements", "ConnectedTo", "RelatingElement", "RelatedElement", False, False),
        RelationSpec("IfcRelConnectsElements", "ConnectedFrom", "RelatedElement", "RelatingElement", False, False),
    )),
    RelationshipState("ports", objects=(
        RelationSpec("IfcRelConnectsPortToElement", "HasPorts", "RelatedElement", "RelatingPort", False, False, True),
    )),
    RelationshipState("coverings", objects=(
        RelationSpec("IfcRelCoversBldgElements", "HasCoverings", "RelatingBuildingElement", "RelatedCoverings", False, True, True),
    )),
    RelationshipState("space_boundaries", objects=(
        RelationSpec("IfcRelSpaceBoundary", "ProvidesBoundaries", "RelatedBuildingElement", "RelatingSpace", False, False, True),
    )),
    RelationshipState("material", associations=(AssociationSpec("IfcRelAssociatesMaterial", "RelatingMaterial"),)),
    RelationshipState("classification", associations=(AssociationSpec("IfcRelAssociatesClassification", "RelatingClassification"),)),
    RelationshipState("document", associations=(AssociationSpec("IfcRelAssociatesDocument", "RelatingDocument"),)),
    RelationshipState("library", associations=(AssociationSpec("IfcRelAssociatesLibrary", "RelatingLibrary"),)),
    RelationshipState("constraint", associations=(AssociationSpec("IfcRelAssociatesConstraint", "RelatingConstraint"),)),
    RelationshipState("approval", associations=(AssociationSpec("IfcRelAssociatesApproval", "RelatingApproval"),)),
    RelationshipState("declarations", objects=(
        RelationSpec("IfcRelDeclares", "HasContext", "RelatedDefinitions", "RelatingContext", True, False, True, True),
    )),
    RelationshipState("structural_members", objects=(
        RelationSpec("IfcRelAssignsToProduct", "HasAssignments", "RelatedObjects", "RelatingProduct", True, False, other_class="IfcStructuralMember"),
    )),
    RelationshipState("flow_controls", objects=(
        RelationSpec("IfcRelFlowControlElements", "HasControlElements", "RelatingFlowElement", "RelatedControlElements", False, True, True),
        RelationSpec("IfcRelFlowControlElements", "AssignedToFlowElement", "RelatedControlElements", "RelatingFlowElement", True, False, True),
    )),
)
