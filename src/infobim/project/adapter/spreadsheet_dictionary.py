from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.project.adapter.federated_spreadsheets import FederatedSpreadsheets
from infobim.project.adapter.spreadsheet_workbook import SpreadsheetWorkbook


class SpreadsheetDictionary:
    """
    The dictionary of a federated workbook: what its sheet ``InfoBIM`` says, one row for each entry the registry has
    (``FederatedSpreadsheets``): the URI of the element, its IFC class, the property and the value the federation has now.

    The URI and the class are the ones the entry was made with, and the property is the one of the entry, so the row of an
    entry is the same for ever, and an element that left the federation leaves its row with no value. The value is what the
    element of the federation says: a number when the value is one, else the text.
    """

    #: The attributes of an element an entry can be about, which are not in a property set.
    ATTRIBUTES: ClassVar[Tuple[str, ...]] = ("GlobalId", "Name", "Tag")

    @classmethod
    def uri_of(cls, guid: str) -> str:
        return f"{IfcElementIndex.SUBJECT_BASE}{guid}"

    @classmethod
    def value_of(cls, element: Any, property_set: Optional[str], property_name: str) -> Any:
        """
        The value the element has for the property, a number when it is one, the text when it is not, and None when it
        has none.

        Raises:
            LookupError: the element has no such attribute, or no such property in the property set.
        """
        if property_set is None:
            if property_name not in cls.ATTRIBUTES:
                raise LookupError(f"{property_name} is not an attribute a dictionary can have; they are {', '.join(cls.ATTRIBUTES)}.")
            value: Any = getattr(element, property_name, None)
            if value is None and not hasattr(element, property_name):
                raise LookupError(f"The element {element.GlobalId} has no attribute {property_name}.")

            return None if value is None else str(value)
        import ifcopenshell.util.element

        sets: Dict[str, Dict[str, Any]] = ifcopenshell.util.element.get_psets(element)
        if property_set not in sets or property_name not in sets[property_set] or property_name == "id":
            raise LookupError(f"The element {element.GlobalId} has no property {property_name} in {property_set}.")

        return cls._cell(sets[property_set][property_name])

    @classmethod
    def rows(cls, project_path: Path, file: str) -> List[List[Any]]:
        """
        The rows of the dictionary of the workbook, in the order of the entries.

        Raises:
            LookupError: the workbook is not federated, or an element in the federation lost the property of its entry.
        """
        import ifcopenshell

        spreadsheet: Dict[str, Any] = FederatedSpreadsheets.find(project_path, file)
        index: Dict[str, Dict[str, Any]] = {entry["guid"]: entry for entry in IfcElementIndex.read(project_path)}
        models: Dict[str, Any] = {}
        rows: List[List[Any]] = []
        for entry in spreadsheet["entries"]:
            value: Any = None
            holder: Optional[Dict[str, Any]] = index.get(entry["guid"])
            if holder is not None:
                if holder["file"] not in models:
                    models[holder["file"]] = ifcopenshell.open(str(project_path / holder["file"]))
                value = cls.value_of(models[holder["file"]].by_guid(entry["guid"]), entry["property_set"], entry["property"])
            rows.append([cls.uri_of(entry["guid"]), entry["ifc_class"], cls.label_of(entry["property_set"], entry["property"]), value])

        return rows

    @staticmethod
    def label_of(property_set: Optional[str], property_name: str) -> str:
        """The text the sheet has for the property: its name, with the property set before it when it has one."""
        return property_name if property_set is None else f"{property_set}.{property_name}"

    @classmethod
    def write(cls, project_path: Path, file: str) -> int:
        """Write the sheet of the workbook from the dictionary, what it had put back; returns the number of rows."""
        rows: List[List[Any]] = cls.rows(project_path, file)
        SpreadsheetWorkbook.write(project_path / file, rows)

        return len(rows)

    @staticmethod
    def _cell(value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, (int, float)):
            return value
        if isinstance(value, (list, tuple)):
            return "; ".join(str(item) for item in value)

        return str(value)
