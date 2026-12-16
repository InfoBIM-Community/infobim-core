from typing import Any, ClassVar, Dict, List, Optional


class IfcElementLocation:
    """
    Where the copy of an element is in the spatial hierarchy: the site, the building, the storey and the space it is in.

    The copy is in a stand-in of the spatial structure element that contains the original, and the stand-in is decomposed by
    the stand-in of the one that decomposes it, up to the IfcProject (see ``IfcStandIn``); each stand-in names what it stands
    in for by the reference it carries (its Identification is the GlobalId, and its Name the name), which is the storey of the
    federation once the storeys are normalized. The levels that are not of these four (a facility, say) are walked through and not
    told; a level the copy is not in is None. An opening is contained in no spatial structure element: it is where the element it voids is,
    which the stand-in for that element says by the one that contains it (see ``IfcStandIn.contain``).
    """

    LEVELS: ClassVar[Dict[str, str]] = {"IfcSite": "site", "IfcBuilding": "building", "IfcBuildingStorey": "storey", "IfcSpace": "space"}

    @classmethod
    def of(cls, element: Any) -> Dict[str, Optional[Dict[str, Optional[str]]]]:
        places: Dict[str, Optional[Dict[str, Optional[str]]]] = {level: None for level in cls.LEVELS.values()}
        containers: List[Any] = [relation.RelatingStructure for relation in (element.ContainedInStructure or [])]
        if not containers:
            voided: List[Any] = [relation.RelatingBuildingElement for relation in (getattr(element, "VoidsElements", None) or [])]
            if len(voided) > 1:
                raise ValueError(f"The {element.is_a()} {element.GlobalId} voids {len(voided)} elements, and it voids one.")
            containers = [relation.RelatingStructure for relation in (voided[0].ContainedInStructure or [])] if voided else []
        if len(containers) > 1:
            raise ValueError(f"The {element.is_a()} {element.GlobalId} is contained in {len(containers)} spatial structure elements, and it is in one.")
        node: Any = containers[0] if containers else None
        while node is not None and not node.is_a("IfcProject"):
            level: Optional[str] = next((name for class_name, name in cls.LEVELS.items() if node.is_a(class_name)), None)
            if level is not None:
                places[level] = cls._place(node)
            wholes: List[Any] = [relation.RelatingObject for relation in (node.Decomposes or []) if relation.is_a("IfcRelAggregates")]
            if len(wholes) > 1:
                raise ValueError(f"The {node.is_a()} {node.GlobalId} is decomposed by {len(wholes)} elements, and it is by one.")
            node = wholes[0] if wholes else None

        return places

    @classmethod
    def _place(cls, stand_in: Any) -> Dict[str, Optional[str]]:
        references: List[Any] = [
            relation.RelatingDocument
            for relation in (stand_in.HasAssociations or [])
            if relation.is_a("IfcRelAssociatesDocument") and relation.RelatingDocument.is_a("IfcDocumentReference")
        ]
        if len(references) != 1:
            raise LookupError(f"The stand-in {stand_in.GlobalId} has {len(references)} references to a document, and it has exactly one.")

        return {"guid": str(references[0].Identification), "name": references[0].Name}
