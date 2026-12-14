from pathlib import Path
from typing import Any, ClassVar, Dict, List

from infobim.ifc.adapter.ifc_datatype import IfcDatatype
from infobim.ifc.adapter.unit_catalog import UnitCatalog
from infobim.project.adapter.units import ProjectUnits


class IfcProjectUnits:
    """
    The units of the IfcProject as a block of its entity, the way a property set is one: a field for each type of unit of IFC
    (``UnitCatalog``), with the unit the project has of the type, or no value when it has none, and the units the person can choose
    for it. The units are in the descriptor of the project (``payload/triple/ifc_project.ttl``), in its ``IfcUnitAssignment``, so
    that is where a change is written, and a type that is left with no value is not written: the project has no unit of it.

    The units that are not of a type listed (the derived units, which are made of other units) are not shown and are not touched.
    """

    GROUP: ClassVar[str] = "IfcUnitAssignment"
    GROUP_LABELS: ClassVar[Dict[str, str]] = {"en": "Units", "pt-br": "Unidades", "es-es": "Unidades"}

    @classmethod
    def read(cls, project: Any) -> List[Dict[str, Any]]:
        """
        A field for each type of unit, in the order the catalog lists them, as ``{"name": …, "labels": {…}, "editable": True,
        "datatype": …, "values": […], "options": […]}``: the empty option is the one that leaves the project with no unit of the type.

        Raises:
            LookupError: the IfcProject has more than one unit of a type.
        """
        declared: Dict[str, Any] = cls._declared(project)

        return [
            {
                "name": unit_type,
                "labels": UnitCatalog.kind(unit_type).labels,
                "editable": True,
                "datatype": IfcDatatype.STRING,
                "values": [UnitCatalog.option_of(declared[unit_type])] if unit_type in declared else [],
                "options": ["", *UnitCatalog.options(unit_type)],
            }
            for unit_type in UnitCatalog.types()
        ]

    @classmethod
    def update(cls, project_path: Path, project: Any, changes: Dict[str, str]) -> List[str]:
        """
        Give the IfcProject the units the changes name, by symbol, for each type of unit, and write the descriptor when a unit changed;
        an empty text leaves the project with no unit of the type. Returns the types whose unit changed: the others, and the units of the
        types the changes do not name, are left as they are.

        Raises:
            ValueError: a type is not one the project has a unit of, or the text is not the symbol of a unit of the type.
            LookupError: the IfcProject has more than one unit of a type.
        """
        current: Dict[str, str] = {field["name"]: (field["values"][0] if field["values"] else "") for field in cls.read(project)}
        replacements: Dict[str, Any] = {}
        for unit_type, option in changes.items():
            UnitCatalog.kind(unit_type)
            if option != current[unit_type]:
                replacements[unit_type] = UnitCatalog.unit(project.file, unit_type, option) if option else None

        if replacements:
            ProjectUnits.assign(project_path, replacements)

        return sorted(replacements)

    @staticmethod
    def _declared(project: Any) -> Dict[str, Any]:
        """The unit the IfcProject has of each type, by the type; the derived units are not of a type of the catalog."""
        assignment: Any = project.UnitsInContext
        declared: Dict[str, Any] = {}
        for unit in (assignment.Units if assignment is not None else []):
            if not unit.is_a("IfcNamedUnit"):
                continue
            unit_type: str = str(unit.UnitType)
            if unit_type in declared:
                raise LookupError(f"The IfcProject has more than one unit of the type {unit_type}, and it has one.")
            declared[unit_type] = unit

        return declared
