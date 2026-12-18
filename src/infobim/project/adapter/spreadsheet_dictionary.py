import re
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.ifc.adapter.element_property_sets import IfcElementPropertySets
from infobim.project.adapter.federated_spreadsheets import FederatedSpreadsheets
from infobim.project.adapter.spreadsheet_workbook import SpreadsheetWorkbook


class SpreadsheetDictionary:
    """
    The dictionary of a federated workbook: what its sheet ``InfoBIM`` says, one row for each entry the registry has
    (``FederatedSpreadsheets``): the URI of the element, its IFC class, the property and the value the federation has now.

    An entry can be a sum instead: the sum of a quantity of the elements of an IFC class whose name matches a regular expression,
    as the federation has them now. Its row has no URI, the class, the text ``Sum of <set>.<quantity> where Name matches <expression>`` (``where Name matches *`` for every element),
    and the sum.

    The URI and the class are the ones the entry was made with, and the property is the one of the entry, so the row of an
    entry is the same for ever (when an entry is removed its row is left empty), and an element that left the federation leaves its row with no value. The value is what the
    element of the federation says: a number when the value is one, else the text.
    """

    #: The expression that stands for every element of the class, named or not; any other is a regular expression.
    ALL: ClassVar[str] = "*"

    #: The attributes of an element an entry can be about, which are not in a property set.
    ATTRIBUTES: ClassVar[Tuple[str, ...]] = ("GlobalId", "Name", "Tag")

    @classmethod
    def uri_of(cls, guid: str) -> str:
        return f"{IfcElementIndex.SUBJECT_BASE}{guid}"

    @classmethod
    def value_of(cls, element: Any, property_set: Optional[str], property_name: str, directory: Path) -> Any:
        """
        The value the element has for the property, a number when it is one, the text when it is not, and None when it
        has none. The element is one of the federation, in a file of the directory, which is where the files of its property
        sets and quantity sets are too.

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
        sets: Dict[str, Dict[str, Any]] = IfcElementPropertySets.federated_sets_of(element, directory)
        if property_set not in sets or property_name not in sets[property_set] or property_name == "id":
            raise LookupError(f"The element {element.GlobalId} has no property {property_name} in {property_set}.")

        return cls._cell(sets[property_set][property_name])

    @classmethod
    def sum_of(cls, project_path: Path, index: List[Dict[str, Any]], ifc_class: str, name_pattern: str, property_set: str, property_name: str) -> float:
        """
        The sum of the quantity of the elements of the federation (the layouts of drawings are not elements) that are of the IFC
        class and have a name that matches the regular expression, looked for anywhere in the name; ``*`` alone is every element of the class.

        Raises:
            ValueError: the expression is not a regular expression, no element matches it, or the quantity of an element is not a number.
            LookupError: an element that matches has no such quantity.
        """
        import ifcopenshell

        if name_pattern == cls.ALL:
            holders: List[Dict[str, Any]] = [entry for entry in index if entry["layout"] is None and entry["ifc_class"] == ifc_class]
        else:
            try:
                expression: "re.Pattern[str]" = re.compile(name_pattern)
            except re.error as error:
                raise ValueError(f"{name_pattern!r} is not a regular expression: {error}.") from error
            holders = [
                entry for entry in index
                if entry["layout"] is None and entry["ifc_class"] == ifc_class and entry["name"] is not None and expression.search(entry["name"]) is not None
            ]
        if not holders:
            raise ValueError(f"No element of {ifc_class} has a name that matches {name_pattern!r}." if name_pattern != cls.ALL else f"The federation has no element of {ifc_class}.")
        models: Dict[str, Any] = {}
        total: float = 0
        for holder in holders:
            if holder["file"] not in models:
                models[holder["file"]] = ifcopenshell.open(str(project_path / holder["file"]))
            value: Any = cls.value_of(models[holder["file"]].by_guid(holder["guid"]), property_set, property_name, (project_path / holder["file"]).parent)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"The {property_name} of the {ifc_class} {holder['name']!r} ({holder['guid']}) is not a number: {value!r}.")
            total += value

        return total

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
            if entry["name_pattern"] is not None:
                total: float = cls.sum_of(project_path, list(index.values()), entry["ifc_class"], entry["name_pattern"], entry["property_set"], entry["property"])
                rows.append([None, entry["ifc_class"], cls.sum_label(entry["property_set"], entry["property"], entry["name_pattern"]), total])
                continue
            value: Any = None
            holder: Optional[Dict[str, Any]] = index.get(entry["guid"])
            if holder is not None:
                if holder["file"] not in models:
                    models[holder["file"]] = ifcopenshell.open(str(project_path / holder["file"]))
                value = cls.value_of(models[holder["file"]].by_guid(entry["guid"]), entry["property_set"], entry["property"], (project_path / holder["file"]).parent)
            rows.append([cls.uri_of(entry["guid"]), entry["ifc_class"], cls.label_of(entry["property_set"], entry["property"]), value])

        return rows

    @staticmethod
    def label_of(property_set: Optional[str], property_name: str) -> str:
        """The text the sheet has for the property: its name, with the property set before it when it has one."""
        return property_name if property_set is None else f"{property_set}.{property_name}"

    @staticmethod
    def sum_label(property_set: str, property_name: str, name_pattern: str) -> str:
        """The text the sheet has for a sum: the quantity that is added up, and the regular expression of the names of the elements."""
        return f"Sum of {property_set}.{property_name} where Name matches {name_pattern}"

    @classmethod
    def write(cls, project_path: Path, file: str) -> int:
        """Write the sheet of the workbook from the dictionary, what it had put back; returns the number of entries."""
        entries: List[Dict[str, Any]] = FederatedSpreadsheets.find(project_path, file)["entries"]
        rows: List[List[Any]] = cls.rows(project_path, file)
        by_index: Dict[int, List[Any]] = {entry["index"]: row for entry, row in zip(entries, rows)}
        # An entry that was removed leaves its row empty, so the rows of the other entries stay where Excel points to them.
        sheet: List[List[Any]] = [by_index.get(index, [None] * len(SpreadsheetWorkbook.COLUMNS)) for index in range(1, max(by_index, default=0) + 1)]
        SpreadsheetWorkbook.write(project_path / file, sheet)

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
