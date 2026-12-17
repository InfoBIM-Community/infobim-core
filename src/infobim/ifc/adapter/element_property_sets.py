from pathlib import Path
from typing import Any, Dict, List

from infobim.ifc.adapter.element_values import IfcValueText
from infobim.ifc.adapter.property_set_files import IfcPropertySetFiles
from infobim.ifc.adapter.term_labels import IfcTermLabels


class IfcElementPropertySets:
    """
    The property sets of an IfcElement, and its quantity sets: each one with the properties it holds, the ones of the
    type of the element included. They are read from the element, so they depend on the model.
    """

    @classmethod
    def read(cls, element: Any) -> List[Dict[str, Any]]:
        """Each set, by its name, as ``{"name": …, "labels": {…}, "properties": [{"name": …, "labels": {…}, "values": […]}]}``."""
        return cls.listed(cls.sets_of(element))

    @classmethod
    def read_federated(cls, element: Any, directory: Path) -> List[Dict[str, Any]]:
        """The sets of ``read`` for an element of the federation, which are the ones it points to in the files of the directory (see ``IfcPropertySetFiles``) and the ones it has."""
        return cls.listed(cls.federated_sets_of(element, directory))

    @staticmethod
    def sets_of(element: Any) -> Dict[str, Dict[str, Any]]:
        """The sets the element has, each by its name, with its properties by name and value, as ``ifcopenshell.util.element.get_psets`` gives them."""
        import ifcopenshell.util.element

        return ifcopenshell.util.element.get_psets(element)

    @classmethod
    def federated_sets_of(cls, element: Any, directory: Path) -> Dict[str, Dict[str, Any]]:
        """
        The sets of an element of the federation: the ones it has and the ones it points to in the files of the directory, each by its name.

        Raises:
            ValueError: a set the element points to has the name of one it has, or of another it points to.
        """
        sets: Dict[str, Dict[str, Any]] = dict(cls.sets_of(element))
        for name, properties in IfcPropertySetFiles.pointed(element, directory).items():
            if name in sets:
                raise ValueError(f"The element {element.GlobalId} has a set named {name}, and points to another of the same name.")
            sets[name] = properties

        return sets

    @staticmethod
    def listed(sets: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [
            {
                "name": set_name,
                "labels": IfcTermLabels.property_set(set_name),
                "properties": [
                    {"name": property_name, "labels": IfcTermLabels.of(property_name), "values": IfcValueText.of(value)}
                    for property_name, value in sets[set_name].items()
                    if property_name != "id"
                ],
            }
            for set_name in sorted(sets)
        ]
