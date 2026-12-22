import re
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from infobim.ifc.adapter.element_index import IfcElementIndex

from infobim.ifc.adapter.element_property_sets import IfcElementPropertySets
from infobim.ifc.adapter.element_values import IfcValueText


class IfcElementPhase:
    """
    The phase of an element of the federation: the ``Status`` of its common property set (``Pset_WallCommon``, ``Pset_BeamCommon``…), as the IFC says it (``NEW``,
    ``EXISTING``, ``DEMOLISH``, ``TEMPORARY``…). An element with no common set, or with no value for ``Status``, has no phase.
    """

    PROPERTY: ClassVar[str] = "Status"
    SET_PATTERN: ClassVar["re.Pattern[str]"] = re.compile(r"Pset_[A-Za-z0-9]+Common")

    @classmethod
    def of(cls, element: Any, directory: Path) -> Optional[str]:
        """
        The phase of the element, the sets it has and the ones it points to in the files of the directory read.

        Raises:
            ValueError: the element has more than one common set with a ``Status``, or its ``Status`` has more than one value: its phase would not be one.
        """
        sets: Dict[str, Dict[str, Any]] = IfcElementPropertySets.federated_sets_of(element, directory)
        found: List[Tuple[str, Any]] = [(name, properties[cls.PROPERTY]) for name, properties in sets.items() if cls.SET_PATTERN.fullmatch(name) and cls.PROPERTY in properties]
        if not found:
            return None
        if len(found) > 1:
            raise ValueError(f"The element {element.GlobalId} has a {cls.PROPERTY} in more than one common set ({', '.join(name for name, _ in found)}), and its phase would not be one.")
        values: List[str] = [text.strip() for text in IfcValueText.of(found[0][1]) if text.strip()]
        if len(values) > 1:
            raise ValueError(f"The {cls.PROPERTY} of the element {element.GlobalId} has more than one value ({', '.join(values)}), and its phase would not be one.")

        return values[0] if values else None

    @classmethod
    def outdated(cls, project_path: Path) -> List[Dict[str, Any]]:
        """
        The elements of the federation (the layouts of drawings are not elements, and have no phase) whose phase in the index is not the one the files of the federation say,
        each as its entry of the index with the ``phase`` the files say. The phase is indexed when the element is federated, so the ones federated before the index had phases
        are here until ``reindex`` runs. It only reads.

        Raises:
            ValueError: an element has no single phase (see ``of``).
        """
        import ifcopenshell

        models: Dict[str, Any] = {}
        found: List[Dict[str, Any]] = []
        for entry in IfcElementIndex.read(project_path):
            if entry["layout"] is not None:
                continue
            file: Path = project_path / entry["file"]
            if entry["file"] not in models:
                models[entry["file"]] = ifcopenshell.open(str(file))
            phase: Optional[str] = cls.of(models[entry["file"]].by_guid(entry["guid"]), file.parent)
            if phase != entry["phase"]:
                found.append({**entry, "phase": phase})

        return found

    @classmethod
    def reindex(cls, project_path: Path) -> int:
        """Say, in the index, the phase the files of the federation say for each element that ``outdated`` lists; returns how many there were."""
        found: List[Dict[str, Any]] = cls.outdated(project_path)
        for entry in found:
            IfcElementIndex.add(project_path, entry)

        return len(found)
