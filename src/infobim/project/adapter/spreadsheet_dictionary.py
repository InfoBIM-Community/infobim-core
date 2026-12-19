import re
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.ifc.adapter.element_property_sets import IfcElementPropertySets
from infobim.ifc.adapter.property_set_files import IfcPropertySetFiles
from infobim.project.adapter.federated_spreadsheets import FederatedSpreadsheets
from infobim.project.adapter.spreadsheet_workbook import SpreadsheetWorkbook


class SpreadsheetDictionary:
    """
    The dictionary of a federated workbook: what its sheet ``InfoBIM`` says, one row for each entry the registry has
    (``FederatedSpreadsheets``): the URI of the element, its IFC class, the property, the value the federation has now and the unit it is in.

    An entry can be a sum instead: the sum of a quantity of the elements of an IFC class whose name matches a name filter,
    as the federation has them now. Its row has no URI, the class, the text ``Sum of <set>.<quantity> where Name matches <filter>`` (``where Name matches *`` for every element),
    and the sum.

    The URI and the class are the ones the entry was made with, and the property is the one of the entry, so the row of an
    entry is the same for ever (when an entry is removed its row is left empty), and an element that left the federation leaves its row with no value. The value is what the
    element of the federation says: a number when the value is one, else the text.
    """

    #: The filter that stands for every element of the class, named or not; any other is a name filter, as ``glob_of`` says.
    ALL: ClassVar[str] = "*"

    @staticmethod
    def glob_of(name_filter: str) -> "re.Pattern[str]":
        """
        The pattern of a name filter, which is what the person types: it has to match the whole name, whatever the case, ``*`` stands for any text (even none)
        and ``?`` for one character, and any other character is itself (``encam*`` is every name that starts with encam, ``*13`` ends with 13, ``*window*`` has window in it).

        Raises:
            ValueError: the filter is empty.
        """
        if not name_filter.strip():
            raise ValueError("The name filter is empty: type part of the name, with * for any text, or * alone for every element.")
        parts = [".*" if character == "*" else "." if character == "?" else re.escape(character) for character in name_filter.strip()]
        return re.compile("".join(parts), re.IGNORECASE | re.DOTALL)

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
    def terms_of(cls, project_path: Path, index: List[Dict[str, Any]], ifc_class: str, name_pattern: str, property_set: str, property_name: str) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """
        What a sum adds up: the elements of the federation (the layouts of drawings are not elements) that are of the IFC class and have a name that matches the name
        filter (``glob_of``; ``*`` alone is every element of the class), each as ``{guid, name, value}`` in the order of their names (``value`` is None for an element that does not have the quantity, which adds nothing), and the unit of the quantity
        (None when it has none).

        Raises:
            ValueError: the filter is empty, no element matches it, no element that matches has the quantity, the quantity of an element is not a number, or the elements have it in different units.
        """
        import ifcopenshell

        if name_pattern == cls.ALL:
            holders: List[Dict[str, Any]] = [entry for entry in index if entry["layout"] is None and entry["ifc_class"] == ifc_class]
        else:
            expression = cls.glob_of(name_pattern)
            holders = [
                entry for entry in index
                if entry["layout"] is None and entry["ifc_class"] == ifc_class and entry["name"] is not None and expression.fullmatch(entry["name"]) is not None
            ]
        if not holders:
            raise ValueError(f"No element of {ifc_class} has a name that matches {name_pattern!r}: the whole name has to match, with * for any text (such as *{name_pattern.strip('*')}*)." if name_pattern != cls.ALL else f"The federation has no element of {ifc_class}.")
        models: Dict[str, Any] = {}
        terms: List[Dict[str, Any]] = []
        units: Dict[str, Optional[str]] = {}
        for holder in sorted(holders, key=lambda each: ((each["name"] or "").lower(), each["guid"])):
            if holder["file"] not in models:
                models[holder["file"]] = ifcopenshell.open(str(project_path / holder["file"]))
            directory: Path = (project_path / holder["file"]).parent
            element: Any = models[holder["file"]].by_guid(holder["guid"])
            # An element that does not have the quantity (or has it empty) is not part of the quantity: it is listed with no value and adds nothing, as a blank in a sum of Excel.
            try:
                value: Any = cls.value_of(element, property_set, property_name, directory)
            except LookupError:
                value = None
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))):
                raise ValueError(f"The {property_name} of the {ifc_class} {holder['name']!r} ({holder['guid']}) is not a number: {value!r}.")
            if value is not None:
                units[holder["guid"]] = cls.unit_of(element, property_set, property_name, directory)
            terms.append({"guid": holder["guid"], "name": holder["name"], "value": value})
        if not units:
            raise ValueError(f"None of the {len(terms)} {ifc_class} elements that match {name_pattern!r} has {property_set}.{property_name}.")
        different: List[str] = sorted({unit or "no unit" for unit in units.values()})
        if len(different) > 1:
            raise ValueError(f"The {property_name} of the {ifc_class} elements that match {name_pattern!r} is in different units: {', '.join(different)}.")

        return terms, next(iter(units.values()))

    @classmethod
    def sum_of(cls, project_path: Path, index: List[Dict[str, Any]], ifc_class: str, name_pattern: str, property_set: str, property_name: str) -> float:
        """The sum of the quantity of the elements ``terms_of`` says, with the same errors."""
        total: float = 0
        for term in cls.terms_of(project_path, index, ifc_class, name_pattern, property_set, property_name)[0]:
            total += term["value"] or 0

        return total

    @staticmethod
    def _symbol(each: Any, model: Any) -> Optional[str]:
        """The symbol of the unit of a property or quantity of a model (``m²``, ``m³``, ``kg``…), or None when the model gives it none."""
        import ifcopenshell.util.unit

        unit: Any = ifcopenshell.util.unit.get_property_unit(each, model)
        if unit is None:
            return None
        symbol: str = ifcopenshell.util.unit.get_unit_symbol(unit)

        return re.sub(r"(?<=[A-Za-z])([23])", lambda match: "²" if match.group(1) == "2" else "³", symbol)

    @staticmethod
    def _definitions_of(element: Any, directory: Path) -> List[Tuple[Any, Any]]:
        """The property set definitions of the element, the ones it has and the ones it points to in the files of the directory, each with the model that holds it."""
        definitions: List[Tuple[Any, Any]] = [
            (relation.RelatingPropertyDefinition, element.file)
            for relation in list(getattr(element, "IsDefinedBy", None) or [])
            if relation.is_a("IfcRelDefinesByProperties")
        ]
        definitions.extend(IfcPropertySetFiles.pointed_definitions(element, directory).values())

        return definitions

    @classmethod
    def units_of(cls, element: Any, directory: Path) -> Dict[str, Dict[str, Optional[str]]]:
        """The unit each property of each set of the element is in, as its model says (None when it gives none): ``{set: {property: unit}}``."""
        units: Dict[str, Dict[str, Optional[str]]] = {}
        for definition, model in cls._definitions_of(element, directory):
            items: List[Any] = list(getattr(definition, "HasProperties", None) or getattr(definition, "Quantities", None) or [])
            units[str(getattr(definition, "Name", None))] = {each.Name: cls._symbol(each, model) for each in items}

        return units

    @classmethod
    def unit_of(cls, element: Any, property_set: Optional[str], property_name: str, directory: Path) -> Optional[str]:
        """
        The symbol of the unit the property of the element is in (``m²``, ``m³``, ``kg``…), as its model says: the unit of the property, or the one the project has for what it
        measures. An attribute, and a property that is not a quantity with a unit, have none.

        Raises:
            LookupError: the element has no such set, or the set has no such property.
        """
        if property_set is None:
            return None
        sets: Dict[str, Dict[str, Optional[str]]] = cls.units_of(element, directory)
        if property_set not in sets:
            raise LookupError(f"The element {element.GlobalId} has no set {property_set}.")
        units: Dict[str, Optional[str]] = sets[property_set]
        if property_name not in units:
            raise LookupError(f"The set {property_set} of the element {element.GlobalId} has no property {property_name}.")

        return units[property_name]

    @staticmethod
    def entry_unit(model_unit: Optional[str], entry: Dict[str, Any]) -> Optional[str]:
        """
        The unit an entry is in: the one its model says now, or the one the person chose when the entry was added, as the model had none then.

        Raises:
            ValueError: the model says a unit now that is not the one the person chose.
        """
        if model_unit is not None and entry["unit"] is not None and model_unit != entry["unit"]:
            raise ValueError(f"The model says {model_unit} for {entry['property']}, and the entry has {entry['unit']}: remove the entry and add it again.")

        return model_unit if model_unit is not None else entry["unit"]

    @staticmethod
    def chosen_unit(model_unit: Optional[str], given: Optional[str], what: str) -> Optional[str]:
        """
        The unit of a value: the one its model says, or, when the model gives none, the one the person chose.

        Raises:
            ValueError: the model has a unit and the person chose another (it is the model's, and it is not changed), or the one chosen is empty.
        """
        if given is not None and not given.strip():
            raise ValueError("The unit is empty: choose one, or do not give it.")
        if model_unit is not None and given is not None:
            raise ValueError(f"The unit of {what} is {model_unit}, as its model says, and it is not changed: do not give a unit.")

        return model_unit if model_unit is not None else (None if given is None else given.strip())

    @classmethod
    def rows(cls, project_path: Path, file: str) -> List[List[Any]]:
        """
        The rows of the dictionary of the workbook, in the order of the entries.

        Raises:
            LookupError: the workbook is not federated.
            ValueError: an entry cannot be calculated.
        """
        described: List[Dict[str, Any]] = cls.describe(project_path, file)
        broken: List[str] = [f"{each['row'][2]} ({each['row'][1]}): {each['error']}" for each in described if each["error"] is not None]
        if broken:
            raise ValueError("The dictionary has entries that cannot be calculated, remove them first: " + " | ".join(broken))

        return [each["row"] for each in described]

    @classmethod
    def describe(cls, project_path: Path, file: str) -> List[Dict[str, Any]]:
        """
        What the dictionary of the workbook says of each entry, in the order of the entries: its ``row`` of the sheet, the ``unit`` the value is in (None when it has none) and,
        for a sum, the ``terms`` it adds up, ``{guid, name, value}`` each, which are the calculation of the value (None for the entry of an element), and the ``error`` of an entry
        that cannot be calculated (None when it can): an element that lost its property, or a name filter that no element matches.

        Raises:
            LookupError: the workbook is not federated.
        """
        spreadsheet: Dict[str, Any] = FederatedSpreadsheets.find(project_path, file)
        index: Dict[str, Dict[str, Any]] = {entry["guid"]: entry for entry in IfcElementIndex.read(project_path)}
        models: Dict[str, Any] = {}
        described: List[Dict[str, Any]] = []
        for entry in spreadsheet["entries"]:
            try:
                described.append(cls._describe_entry(project_path, entry, index, models))
            except (LookupError, ValueError) as error:
                # The entry is shown with what is wrong with it, so that it can be seen and removed: one entry that cannot be calculated must not hide the others.
                label: str = cls.label_of(entry["property_set"], entry["property"]) if entry["name_pattern"] is None else cls.sum_label(entry["property_set"], entry["property"], entry["name_pattern"])
                uri: Optional[str] = cls.uri_of(entry["guid"]) if entry["name_pattern"] is None else None
                described.append({"row": [uri, entry["ifc_class"], label, None, None], "unit": None, "terms": None, "error": str(error)})

        return described

    @classmethod
    def _describe_entry(cls, project_path: Path, entry: Dict[str, Any], index: Dict[str, Dict[str, Any]], models: Dict[str, Any]) -> Dict[str, Any]:
        """What the dictionary says of one entry; ``error`` is None because it could be calculated."""
        import ifcopenshell

        if entry["name_pattern"] is not None:
            terms, model_unit = cls.terms_of(project_path, list(index.values()), entry["ifc_class"], entry["name_pattern"], entry["property_set"], entry["property"])
            unit = cls.entry_unit(model_unit, entry)
            total: float = 0
            for term in terms:
                total += term["value"] or 0
            row: List[Any] = [None, entry["ifc_class"], cls.sum_label(entry["property_set"], entry["property"], entry["name_pattern"]), total, unit]
            return {"row": row, "unit": unit, "terms": terms, "error": None}
        value: Any = None
        unit = None
        holder: Optional[Dict[str, Any]] = index.get(entry["guid"])
        if holder is not None:
            if holder["file"] not in models:
                models[holder["file"]] = ifcopenshell.open(str(project_path / holder["file"]))
            directory: Path = (project_path / holder["file"]).parent
            element: Any = models[holder["file"]].by_guid(entry["guid"])
            value = cls.value_of(element, entry["property_set"], entry["property"], directory)
            unit = cls.entry_unit(cls.unit_of(element, entry["property_set"], entry["property"], directory), entry)

        return {"row": [cls.uri_of(entry["guid"]), entry["ifc_class"], cls.label_of(entry["property_set"], entry["property"]), value, unit], "unit": unit, "terms": None, "error": None}

    @staticmethod
    def label_of(property_set: Optional[str], property_name: str) -> str:
        """The text the sheet has for the property: its name, with the property set before it when it has one."""
        return property_name if property_set is None else f"{property_set}.{property_name}"

    @staticmethod
    def sum_label(property_set: str, property_name: str, name_pattern: str) -> str:
        """The text the sheet has for a sum: the quantity that is added up, and the name filter of the elements."""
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
