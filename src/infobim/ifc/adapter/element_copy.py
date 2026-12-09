from typing import Any, Dict, List, Tuple


class IfcElementCopy:
    """
    An IFC element, with its attributes, copied to another IFC model.

    What is copied is every attribute that is not a reference to another entity: the identity, the names, the tag, the
    predefined type, and any value of a simple or an enumerated type. The attributes that name another entity of the
    model it comes from (its placement, its representation, its owner) are left out, and so is any aggregate that holds
    one: they mean something only in that model. An attribute with no value is not copied either, for there is none.
    """

    @classmethod
    def copy(cls, element: Any, model: Any) -> Tuple[Any, List[str], List[str]]:
        """
        Copy the element to the model.

        Returns the copy, the names of the attributes that were copied and the names of the ones that are references,
        which were not.
        """
        values: Dict[str, Any] = {}
        references: List[str] = []
        for name, value in element.get_info(include_identifier=False, recursive=False).items():
            if name == "type" or value is None:
                continue
            if cls.is_reference(value):
                references.append(name)
                continue
            values[name] = cls.plain(model, value)

        return model.create_entity(element.is_a(), **values), list(values), references

    @classmethod
    def is_reference(cls, value: Any) -> bool:
        """Whether the value is, or holds, a reference to an entity of the model it comes from."""
        import ifcopenshell

        if isinstance(value, ifcopenshell.entity_instance):
            return value.id() != 0
        if isinstance(value, (tuple, list)):
            return any(cls.is_reference(item) for item in value)

        return False

    @classmethod
    def plain(cls, model: Any, value: Any) -> Any:
        """The value, which is not a reference, as the model takes it: a value of a defined type is made again in it."""
        import ifcopenshell

        if isinstance(value, ifcopenshell.entity_instance):
            return model.create_entity(value.is_a(), value.wrappedValue)
        if isinstance(value, (tuple, list)):
            return tuple(cls.plain(model, item) for item in value)

        return value
