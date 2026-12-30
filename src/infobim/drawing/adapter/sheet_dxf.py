from pathlib import Path
from typing import Any, ClassVar, Dict, List, Sequence

import ezdxf
from ezdxf.document import Drawing


class SheetTemplateDxf:
    """
    Read the fillable title-block fields of a sheet template, and write a DXF
    whose INSERT attributes carry the values of one sheet.

    The fields are the ATTDEF tags of the blocks of the file. A template with
    no ATTDEF is refused: there is nothing to fill. Generating a sheet copies
    the template and writes each tag on every INSERT that carries it. Placing
    model views on the sheet is left open: this writes only the title block.
    """

    ENCODING: ClassVar[str] = "utf-8"

    @classmethod
    def fields_of(cls, path: Path) -> List[str]:
        """The ATTDEF tags of the template, unique and sorted."""
        document: Drawing = cls._open(path)
        tags: List[str] = []
        for block in document.blocks:
            for entity in block:
                if entity.dxftype() != "ATTDEF":
                    continue
                tag: str = str(entity.dxf.tag).strip()
                if not tag:
                    raise ValueError(f"The template {path} has an ATTDEF with no tag.")
                if tag not in tags:
                    tags.append(tag)
        if not tags:
            raise ValueError(
                f"The template {path} has no DXF block attribute definition (ATTDEF), "
                "so it has no fillable title block field."
            )
        return sorted(tags)

    @classmethod
    def generate(cls, template: Path, destination: Path, values: Dict[str, str]) -> Path:
        """
        Copy the template to ``destination`` with the title block attributes filled.

        A tag of the template with no value is written blank: the title block fields are not mandatory.

        Raises:
            ValueError: a value names a tag the template does not have.
        """
        fields: List[str] = cls.fields_of(template)
        # A title block field is not mandatory: one with no value is written blank.
        values = {tag: (str(values[tag]) if tag in values and str(values[tag]).strip() else "") for tag in fields} | {
            tag: value for tag, value in values.items() if tag not in fields
        }
        unknown: List[str] = sorted(tag for tag in values if tag not in fields)
        if unknown:
            raise ValueError(f"The template {template} has no title block field {unknown}.")

        document: Drawing = cls._open(template)
        filled: int = 0
        for insert in document.modelspace().query("INSERT"):
            filled += cls._fill_insert(insert, values)
        for layout in document.layouts:
            if layout.name.lower() == "model":
                continue
            for insert in layout.query("INSERT"):
                filled += cls._fill_insert(insert, values)
        if filled == 0:
            raise ValueError(
                f"The template {template} has ATTDEF tags and no INSERT attribute to fill."
            )

        destination.parent.mkdir(parents=True, exist_ok=True)
        document.saveas(destination)
        return destination

    @staticmethod
    def _fill_insert(insert: Any, values: Dict[str, str]) -> int:
        filled: int = 0
        for attrib in insert.attribs:
            tag: str = str(attrib.dxf.tag)
            if tag not in values:
                continue
            attrib.dxf.text = values[tag]
            filled += 1
        return filled

    @staticmethod
    def _open(path: Path) -> Drawing:
        if not path.is_file():
            raise FileNotFoundError(f"The DXF template {path} is not a file.")
        try:
            return ezdxf.readfile(str(path))
        except Exception as error:
            raise ValueError(f"The file {path} is not a readable DXF: {error}") from error

    @classmethod
    def require_paper_size(cls, paper_size: str) -> str:
        from infobim.drawing.domain.model.sheet_template import SheetTemplateContract

        code: str = paper_size.strip().upper()
        if code not in SheetTemplateContract.PAPER_SIZES:
            known: Sequence[str] = tuple(SheetTemplateContract.PAPER_SIZES)
            raise ValueError(f"The paper size {paper_size!r} is not one of {list(known)}.")
        return code
