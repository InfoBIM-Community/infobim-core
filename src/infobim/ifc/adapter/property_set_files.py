import uuid
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Tuple

from infobim.ifc.adapter.triple_model import IfcModelFromTriples


class IfcPropertySetFiles:
    """
    The property sets an IFC element is defined by, each one copied to an IFC file of its own, and the pointers to them.

    A set is the IfcPropertySetDefinition an IfcRelDefinesByProperties of the element names: the property sets and the
    quantity sets, with the properties they hold and everything those reach. Each is written to ``<GlobalId of the
    set>.ifc`` of the directory, in a model made by ``IfcModelFromTriples`` from what the project says (its IfcProject and
    its units), in the schema of the model the element is in. A set that many elements are defined by is one file.

    The element does not hold its sets, so it points to them: for each one the model of the element gets an
    IfcBuildingElementProxy whose Tag is ``refersTo#<GlobalId of the set>``, and the proxies are assigned to the element
    by one IfcRelAssignsToProduct. The GlobalIds of the proxies and of the relationship are made from the ones of the set
    and of the element, so that federating the element again gives the same ones.
    """

    TAG_PREFIX: ClassVar[str] = "refersTo#"

    @classmethod
    def referenced(cls, element: Any) -> List[Any]:
        """
        The sets the element is defined by, in the order of its relationships, each once.

        Raises:
            ValueError: a relationship names a definition that is not a property set definition.
        """
        sets: Dict[str, Any] = {}
        for relation in list(getattr(element, "IsDefinedBy", None) or []):
            if not relation.is_a("IfcRelDefinesByProperties"):
                continue
            definitions: Any = relation.RelatingPropertyDefinition
            for definition in definitions if isinstance(definitions, (tuple, list)) else [definitions]:
                if not definition.is_a("IfcPropertySetDefinition"):
                    raise ValueError(f"The element {element.GlobalId} is defined by an {definition.is_a()}, which is not a property set definition.")
                sets.setdefault(str(definition.GlobalId), definition)

        return list(sets.values())

    @classmethod
    def pointed_definitions(cls, element: Any, directory: Path) -> Dict[str, Tuple[Any, Any]]:
        """
        The property set definitions the element points to, from their files in the directory: each by its name, with the model that holds it (which has to be kept while the
        definition is used). A proxy assigned to the element that points to anything else than a set of a file of the directory is not a pointer to a set.

        Raises:
            ValueError: the element points to two sets of the same name.
        """
        import ifcopenshell

        sets: Dict[str, Tuple[Any, Any]] = {}
        for relation in element.file.get_inverse(element):
            if not relation.is_a("IfcRelAssignsToProduct") or relation.RelatingProduct != element:
                continue
            for proxy in relation.RelatedObjects:
                tag: Any = getattr(proxy, "Tag", None)
                if not proxy.is_a("IfcBuildingElementProxy") or not isinstance(tag, str) or not tag.startswith(cls.TAG_PREFIX):
                    continue
                path: Path = directory / f"{tag[len(cls.TAG_PREFIX):]}.ifc"
                if not path.is_file():
                    continue
                model: Any = ifcopenshell.open(str(path))
                definitions: List[Any] = [item for item in model.by_type("IfcPropertySetDefinition") if str(item.GlobalId) == tag[len(cls.TAG_PREFIX):]]
                if not definitions:
                    continue
                name: str = str(definitions[0].Name)
                if name in sets:
                    raise ValueError(f"The element {element.GlobalId} points to two sets named {name}.")
                sets[name] = (definitions[0], model)

        return sets

    @classmethod
    def pointed(cls, element: Any, directory: Path) -> Dict[str, Dict[str, Any]]:
        """
        The property sets and quantity sets the element points to, read from their files in the directory: each by its name, with its
        properties by name and value (and ``id``, the number of the set in its file), as ``ifcopenshell.util.element.get_psets`` gives them.

        Raises:
            ValueError: the element points to two sets of the same name.
        """
        import ifcopenshell.util.element

        return {name: ifcopenshell.util.element.get_property_definition(definition) for name, (definition, _model) in cls.pointed_definitions(element, directory).items()}

    @classmethod
    def write(cls, project_path: Path, schema: str, definition: Any, directory: Path) -> Path:
        """Write the set, with what it reaches, to a new IFC file named by its GlobalId, in a model of the project."""
        model: Any = IfcModelFromTriples().create(project_path, schema)
        model.add(definition)
        target: Path = directory / f"{definition.GlobalId}.ifc"
        model.write(str(target))

        return target

    @classmethod
    def point(cls, model: Any, element: Any, set_guids: List[str]) -> List[Any]:
        """
        Make in the model, for each set, the proxy that points to it, and assign the proxies to the element, which is in the model.

        Returns the proxies, in the order of the sets.
        """
        if not set_guids:
            return []

        proxies: List[Any] = [
            model.create_entity(
                "IfcBuildingElementProxy",
                GlobalId=cls._guid("proxy", element.GlobalId, set_guid),
                Name=f"{cls.TAG_PREFIX}{set_guid}",
                Tag=f"{cls.TAG_PREFIX}{set_guid}",
            )
            for set_guid in set_guids
        ]
        model.create_entity(
            "IfcRelAssignsToProduct",
            GlobalId=cls._guid("assigns", element.GlobalId),
            RelatedObjects=proxies,
            RelatingProduct=element,
        )

        return proxies

    @staticmethod
    def _guid(*parts: str) -> str:
        """A GlobalId made from the parts, so that the same parts give the same one."""
        import ifcopenshell.guid

        return ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, "urn:infobim:" + "/".join(parts)).hex)
