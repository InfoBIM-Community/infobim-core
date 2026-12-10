from pathlib import Path
from typing import Any, ClassVar, List, Optional

from infobim.ifc.adapter.schema import IfcProjectSchemaResolver
from infobim.ifc.adapter.schema_identifier import IfcSchemaIdentifier
from infobim.ifc.domain.exception.creation import IfcSchemaIdentifierNotRegisteredError


class IfcElementClasses:
    """
    The classes an element of the federation can be made of.

    They are the classes of the IFC schema the project declares (the release its IfcProject is typed with) that are a kind of
    ``IfcElement`` and are not abstract: an abstract class (``IfcBuildingElement``, ``IfcDistributionElement``) has no instance to
    make. The schema is the project's, read from its IfcProject, so the classes are the ones an element can be written in, and a
    class of another release is not offered.
    """

    ROOT: ClassVar[str] = "IfcElement"

    @classmethod
    def schema_of(cls, project_path: Path) -> str:
        """
        The identifier the IFC reader gives the schema the project declares (``IFC4X3_ADD2`` for IFC 4.3).

        Raises:
            IfcProjectSchemaNotResolvedError: the project declares no IfcProject, or not one schema.
            IfcSchemaIdentifierNotRegisteredError: the reader has no identifier registered for the schema the project declares.
        """
        schema_uri: str = IfcProjectSchemaResolver().resolve(project_path)
        identifier: Optional[str] = IfcSchemaIdentifier.identifier_of(schema_uri)
        if identifier is None:
            raise IfcSchemaIdentifierNotRegisteredError(
                f"No IFC reader schema is registered for the schema the project declares: {schema_uri}."
            )

        return identifier

    @classmethod
    def names(cls, schema: str) -> List[str]:
        """The names of the classes an element can be made of in the schema, in order."""
        import ifcopenshell.ifcopenshell_wrapper as wrapper

        names: List[str] = []
        for declaration in wrapper.schema_by_name(schema).declarations():
            entity: Any = declaration.as_entity()
            if entity is None or entity.is_abstract() or not cls._is_kind_of(entity, cls.ROOT):
                continue
            names.append(str(entity.name()))

        return sorted(names)

    @classmethod
    def require(cls, schema: str, ifc_class: str) -> None:
        """
        Raises:
            LookupError: the class is not one an element can be made of in the schema.
        """
        if ifc_class not in cls.names(schema):
            raise LookupError(
                f"{ifc_class} is not a class an element of the federation can be made of in the schema {schema}; "
                f"'infobim project --federate-new --list' lists the ones it can."
            )

    @staticmethod
    def _is_kind_of(entity: Any, ancestor: str) -> bool:
        """Whether the class is the ancestor or a kind of it, by the supertypes the schema declares."""
        while entity is not None:
            if str(entity.name()) == ancestor:
                return True
            entity = entity.supertype()

        return False
