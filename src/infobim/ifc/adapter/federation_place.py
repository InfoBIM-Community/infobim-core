from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from infobim.ifc.adapter.element_index import IfcElementIndex


class FederationPlace:
    """The classes of a place that can be created in the federation: they are not elements, so they are not among the classes of one."""

    SITE_CLASS: ClassVar[str] = "IfcSite"
    BUILDING_CLASS: ClassVar[str] = "IfcBuilding"
    STOREY_CLASS: ClassVar[str] = "IfcBuildingStorey"
    CLASSES: ClassVar[Tuple[str, ...]] = (SITE_CLASS, BUILDING_CLASS, STOREY_CLASS)
    #: The class of the place a new place is created in; a site is in none.
    PARENTS: ClassVar[Dict[str, str]] = {BUILDING_CLASS: SITE_CLASS, STOREY_CLASS: BUILDING_CLASS}
    #: The level of the index each class of a place is.
    LEVELS: ClassVar[Dict[str, str]] = {SITE_CLASS: "site", BUILDING_CLASS: "building", STOREY_CLASS: "storey"}

    @classmethod
    def levels_under(cls, project_path: Path, parent_guid: str, parent_class: str) -> Dict[str, Optional[Dict[str, Any]]]:
        """
        The levels of the index of a place that is in the parent: the parent and the places above it.

        The parent is a place created in the federation, which is an element of the index, or one the elements of the index are in.

        Raises:
            LookupError: the index has no place of that class with the GlobalId.
            ValueError: the elements of the index put the parent under different places.
        """
        level: str = cls.LEVELS[parent_class]
        above: Tuple[str, ...] = IfcElementIndex.LEVELS[:IfcElementIndex.LEVELS.index(level)]
        entries: List[Dict[str, Any]] = IfcElementIndex.read(project_path)
        own: List[Dict[str, Any]] = [entry for entry in entries if entry["guid"] == parent_guid and entry["ifc_class"] == parent_class]
        inside: List[Dict[str, Any]] = [entry for entry in entries if entry[level] is not None and entry[level]["guid"] == parent_guid]
        found: List[Dict[str, Any]] = own or inside
        if not found:
            raise LookupError(f"The federation has no {parent_class} with the GlobalId {parent_guid}.")
        paths: set = {tuple(None if entry[name] is None else entry[name]["guid"] for name in above) for entry in found}
        if len(paths) > 1:
            raise ValueError(f"The elements of the federation put the {parent_class} {parent_guid} under different places: {sorted(map(str, paths))}.")

        first: Dict[str, Any] = found[0]
        levels: Dict[str, Optional[Dict[str, Any]]] = {name: None for name in IfcElementIndex.LEVELS}
        levels.update({name: first[name] for name in above})
        levels[level] = {"guid": parent_guid, "name": own[0]["name"] if own else first[level]["name"]}

        return levels
