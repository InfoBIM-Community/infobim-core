import os
import posixpath
import re
import tempfile
import zipfile
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape, quoteattr

Cell = Any


class SpreadsheetWorkbook:
    """
    What the federation adds to an Excel workbook (.xlsx): one sheet, ``InfoBIM``, with one table, ``InfoBIM``, that holds
    the dictionary of what the federation says to the workbook, one row for each value: the URI of the element, its IFC
    class, the property, the value and the unit the value is in (empty when it has none; it is the last column, so the cells of the first four stay where they were). The cells of the workbook point to the cells of that sheet, or look them up in
    the table, and what the person writes in the workbook is the person's own.

    The workbook is changed at the level of its zip: the sheet, its table and the three parts that name them (the list of
    sheets, its relationships and the content types) are written, and every other part (the sheets of the person, the
    charts, the drawings, the styles) is copied byte by byte, so nothing the person made is lost. The sheet is written
    whole every time: what is in it is what the dictionary says, and what was changed in it is put back. The sheet is
    protected, with no password, so that Excel warns before a change; the protection is part of what is put back.
    """

    SHEET_NAME: ClassVar[str] = "InfoBIM"
    TABLE_NAME: ClassVar[str] = "InfoBIM"
    COLUMNS: ClassVar[Tuple[str, ...]] = ("URI", "Class", "Property", "Value", "Unit")
    FIRST_ROW: ClassVar[int] = 2

    WORKBOOK_PART: ClassVar[str] = "xl/workbook.xml"
    RELATIONSHIPS_PART: ClassVar[str] = "xl/_rels/workbook.xml.rels"
    CONTENT_TYPES_PART: ClassVar[str] = "[Content_Types].xml"
    WORKSHEET_TYPE: ClassVar[str] = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"
    TABLE_RELATIONSHIP_TYPE: ClassVar[str] = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/table"
    WORKSHEET_CONTENT_TYPE: ClassVar[str] = "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"
    TABLE_CONTENT_TYPE: ClassVar[str] = "application/vnd.openxmlformats-officedocument.spreadsheetml.table+xml"

    @classmethod
    def write(cls, path: Path, rows: Sequence[Sequence[Cell]]) -> None:
        """
        Put the rows in the sheet of the workbook, below the header, the sheet and the table made when the workbook has
        none, and nothing of the workbook changed but them. A cell is a number or a text; a ``None`` is an empty cell.

        Raises:
            FileNotFoundError: the workbook is not a file.
            ValueError: the file is not a workbook, a row has not one cell for each column, or the workbook has a
                sheet or a table of the name that is not the one the federation made.
        """
        if not path.is_file():
            raise FileNotFoundError(f"The workbook {path} is not a file.")
        row: Sequence[Cell]
        for row in rows:
            if len(row) != len(cls.COLUMNS):
                raise ValueError(f"A row of the dictionary has {len(row)} cells, and the sheet has {len(cls.COLUMNS)} columns.")
        try:
            archive: zipfile.ZipFile = zipfile.ZipFile(path)
        except zipfile.BadZipFile as error:
            raise ValueError(f"{path} is not an Excel workbook: it is not a zip file.") from error
        with archive:
            parts: Dict[str, bytes] = {name: archive.read(name) for name in archive.namelist()}
            order: List[str] = archive.namelist()
        for required in (cls.WORKBOOK_PART, cls.RELATIONSHIPS_PART, cls.CONTENT_TYPES_PART):
            if required not in parts:
                raise ValueError(f"{path} is not an Excel workbook: it has no {required}.")

        workbook: str = parts[cls.WORKBOOK_PART].decode("utf-8")
        relationships: str = parts[cls.RELATIONSHIPS_PART].decode("utf-8")
        content_types: str = parts[cls.CONTENT_TYPES_PART].decode("utf-8")

        sheet_part: str
        table_part: str
        existing: Optional[str] = cls._sheet_target(workbook, relationships)
        if existing is None:
            sheet_part = cls._free_name(parts, "xl/worksheets/sheet{}.xml")
            table_part = cls._free_name(parts, "xl/tables/table{}.xml")
            table_id: int = cls._next_table_id(parts)
            sheet_id: int = max([0, *(int(value) for value in re.findall(r'<sheet\b[^>]*\bsheetId="(\d+)"', workbook))]) + 1
            relationship_id: str = cls._free_relationship_id(relationships)
            workbook = cls._add_sheet(workbook, sheet_id, relationship_id)
            relationships = relationships.replace(
                "</Relationships>",
                f'<Relationship Id="{relationship_id}" Type="{cls.WORKSHEET_TYPE}" Target="/{sheet_part}"/></Relationships>',
            )
            content_types = content_types.replace(
                "</Types>",
                f'<Override PartName="/{sheet_part}" ContentType="{cls.WORKSHEET_CONTENT_TYPE}"/>'
                f'<Override PartName="/{table_part}" ContentType="{cls.TABLE_CONTENT_TYPE}"/></Types>',
            )
            parts[cls.WORKBOOK_PART] = workbook.encode("utf-8")
            parts[cls.RELATIONSHIPS_PART] = relationships.encode("utf-8")
            parts[cls.CONTENT_TYPES_PART] = content_types.encode("utf-8")
        else:
            sheet_part = existing
            table_part, table_id = cls._table_of(parts, sheet_part)

        sheet_name: str = Path(sheet_part).name
        parts[sheet_part] = cls._sheet_xml(rows).encode("utf-8")
        parts[f"xl/worksheets/_rels/{sheet_name}.rels"] = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{cls.TABLE_RELATIONSHIP_TYPE}" Target="/{table_part}"/></Relationships>'
        ).encode("utf-8")
        parts[table_part] = cls._table_xml(table_id, len(rows)).encode("utf-8")

        cls._save(path, parts, [*order, *(name for name in parts if name not in order)])

    @classmethod
    def read(cls, path: Path) -> List[List[Cell]]:
        """
        The rows of the sheet below its header, as the workbook has them: an empty list when the workbook has no sheet
        of the federation. A cell is the number or the text it holds.

        Raises:
            ValueError: the file is not a workbook.
        """
        try:
            archive: zipfile.ZipFile = zipfile.ZipFile(path)
        except zipfile.BadZipFile as error:
            raise ValueError(f"{path} is not an Excel workbook: it is not a zip file.") from error
        with archive:
            parts: Dict[str, bytes] = {name: archive.read(name) for name in archive.namelist()}
        if cls.WORKBOOK_PART not in parts or cls.RELATIONSHIPS_PART not in parts:
            raise ValueError(f"{path} is not an Excel workbook.")
        target: Optional[str] = cls._sheet_target(parts[cls.WORKBOOK_PART].decode("utf-8"), parts[cls.RELATIONSHIPS_PART].decode("utf-8"))
        if target is None:
            return []
        xml: str = parts[target].decode("utf-8")
        rows: List[List[Cell]] = []
        for row in re.findall(r"<row\b[^>]*>(.*?)</row>", xml, flags=re.S)[1:]:
            cells: List[Cell] = [None] * len(cls.COLUMNS)
            for reference, attributes, body in re.findall(r'<c r="([A-Z]+)\d+"([^>]*?)(?:/>|>(.*?)</c>)', row, flags=re.S):
                index: int = ord(reference) - ord("A")
                if index >= len(cells) or not body:
                    continue
                text: List[str] = re.findall(r"<t[^>]*>(.*?)</t>", body, flags=re.S)
                if text:
                    cells[index] = cls._unescape("".join(text))
                else:
                    value: List[str] = re.findall(r"<v>(.*?)</v>", body, flags=re.S)
                    cells[index] = float(value[0]) if value else None
            rows.append(cells)

        return rows

    @classmethod
    def _sheet_target(cls, workbook: str, relationships: str) -> Optional[str]:
        """The part of the sheet of the federation, or None when the workbook has none."""
        for attributes in re.findall(r"<sheet\b([^>]*)/?>", workbook):
            name: Optional[re.Match] = re.search(r'\bname="([^"]*)"', attributes)
            if name is None or cls._unescape(name.group(1)) != cls.SHEET_NAME:
                continue
            identifier: Optional[re.Match] = re.search(r'\br:id="([^"]*)"', attributes)
            if identifier is None:
                raise ValueError(f"The sheet {cls.SHEET_NAME} of the workbook has no relationship.")
            for relationship in re.findall(r"<Relationship\b([^>]*)/?>", relationships):
                if re.search(rf'\bId="{re.escape(identifier.group(1))}"', relationship):
                    target: Optional[re.Match] = re.search(r'\bTarget="([^"]*)"', relationship)
                    if target is None:
                        raise ValueError(f"The relationship {identifier.group(1)} of the workbook has no target.")
                    value: str = target.group(1)
                    return value[1:] if value.startswith("/") else f"xl/{value}"
            raise ValueError(f"The sheet {cls.SHEET_NAME} of the workbook points to a relationship the workbook does not have.")

        return None

    @classmethod
    def _table_of(cls, parts: Dict[str, bytes], sheet_part: str) -> Tuple[str, int]:
        """The part of the table of the sheet and its id: the table the federation made, as the sheet says it."""
        relationships_part: str = f"xl/worksheets/_rels/{Path(sheet_part).name}.rels"
        if relationships_part not in parts:
            raise ValueError(f"The sheet {cls.SHEET_NAME} of the workbook is not the one the federation made: it has no table.")
        for relationship in re.findall(r"<Relationship\b([^>]*)/?>", parts[relationships_part].decode("utf-8")):
            if cls.TABLE_RELATIONSHIP_TYPE in relationship:
                target: Optional[re.Match] = re.search(r'\bTarget="([^"]*)"', relationship)
                if target is None:
                    break
                value: str = target.group(1)
                table_part: str = value[1:] if value.startswith("/") else posixpath.normpath(posixpath.join("xl/worksheets", value))
                if table_part not in parts:
                    raise ValueError(f"The table {table_part} of the sheet {cls.SHEET_NAME} is not in the workbook.")
                identifier: Optional[re.Match] = re.search(r'<table\b[^>]*\bid="(\d+)"', parts[table_part].decode("utf-8"))
                if identifier is None:
                    raise ValueError(f"The table {table_part} has no id.")

                return table_part, int(identifier.group(1))
        raise ValueError(f"The sheet {cls.SHEET_NAME} of the workbook is not the one the federation made: it has no table.")

    @classmethod
    def _add_sheet(cls, workbook: str, sheet_id: int, relationship_id: str) -> str:
        entry: str = (
            f'<sheet xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            f'name={quoteattr(cls.SHEET_NAME)} sheetId="{sheet_id}" state="visible" r:id="{relationship_id}"/>'
        )
        if "</sheets>" not in workbook:
            raise ValueError("The workbook has no list of sheets.")

        return workbook.replace("</sheets>", f"{entry}</sheets>")

    @staticmethod
    def _free_name(parts: Dict[str, bytes], pattern: str) -> str:
        number: int = 1
        while pattern.format(number) in parts:
            number += 1

        return pattern.format(number)

    @staticmethod
    def _free_relationship_id(relationships: str) -> str:
        used: set = set(re.findall(r'\bId="([^"]*)"', relationships))
        number: int = 1
        while f"rId{number}" in used:
            number += 1

        return f"rId{number}"

    @staticmethod
    def _next_table_id(parts: Dict[str, bytes]) -> int:
        identifiers: List[int] = [
            int(value)
            for name, body in parts.items()
            if name.startswith("xl/tables/") and name.endswith(".xml")
            for value in re.findall(r'<table\b[^>]*\bid="(\d+)"', body.decode("utf-8"))
        ]

        return max([0, *identifiers]) + 1

    @classmethod
    def _sheet_xml(cls, rows: Sequence[Sequence[Cell]]) -> str:
        letters: str = "ABCDEFGH"
        body: List[str] = []
        table: List[Sequence[Cell]] = [cls.COLUMNS, *rows]
        index: int
        row: Sequence[Cell]
        for index, row in enumerate(table, start=1):
            cells: List[str] = []
            column: int
            value: Cell
            for column, value in enumerate(row):
                reference: str = f"{letters[column]}{index}"
                if value is None:
                    continue
                if isinstance(value, bool) or not isinstance(value, (int, float, str)):
                    raise ValueError(f"The cell {reference} of the dictionary has {value!r}, and a cell is a number or a text.")
                if isinstance(value, str):
                    cells.append(f'<c r="{reference}" t="inlineStr"><is><t xml:space="preserve">{escape(value)}</t></is></c>')
                else:
                    cells.append(f'<c r="{reference}"><v>{value!r}</v></c>')
            body.append(f'<row r="{index}">{"".join(cells)}</row>')

        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<dimension ref="A1:{letters[len(cls.COLUMNS) - 1]}{len(table)}"/>'
            '<cols><col min="1" max="1" width="48" customWidth="1"/><col min="2" max="3" width="28" customWidth="1"/>'
            '<col min="4" max="4" width="24" customWidth="1"/><col min="5" max="5" width="12" customWidth="1"/></cols>'
            f'<sheetData>{"".join(body)}</sheetData>'
            '<sheetProtection sheet="1" objects="1" scenarios="1"/>'
            '<tableParts count="1"><tablePart r:id="rId1"/></tableParts></worksheet>'
        )

    @classmethod
    def _table_xml(cls, table_id: int, rows: int) -> str:
        reference: str = f"A1:{'ABCDEFGH'[len(cls.COLUMNS) - 1]}{rows + 1}"
        columns: str = "".join(f"<tableColumn id=\"{number}\" name={quoteattr(name)}/>" for number, name in enumerate(cls.COLUMNS, start=1))

        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<table xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            f'id="{table_id}" name={quoteattr(cls.TABLE_NAME)} displayName={quoteattr(cls.TABLE_NAME)} ref="{reference}" totalsRowShown="0">'
            f'<autoFilter ref="{reference}"/><tableColumns count="{len(cls.COLUMNS)}">{columns}</tableColumns>'
            '<tableStyleInfo name="TableStyleMedium2" showFirstColumn="0" showLastColumn="0" showRowStripes="1" showColumnStripes="0"/></table>'
        )

    @staticmethod
    def _unescape(text: str) -> str:
        return text.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")

    @staticmethod
    def _save(path: Path, parts: Dict[str, bytes], order: List[str]) -> None:
        """Write the workbook beside the old one and put it in its place, so that a failure leaves the old one whole."""
        handle: int
        temporary: str
        handle, temporary = tempfile.mkstemp(dir=str(path.parent), suffix=".xlsx.tmp")
        os.close(handle)
        try:
            with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as target:
                for name in order:
                    target.writestr(name, parts[name])
            os.replace(temporary, path)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise
