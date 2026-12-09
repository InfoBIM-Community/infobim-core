"""Convert a local DWG file into a DXF kept in the project, named after the hash of the DWG."""

from pathlib import Path

from infobim.drawing.adapter.dwg_node import DwgNodeScript
from infobim.drawing.adapter.transformation_payload import SheetDocumentPath


class DwgToDxfConverter:
    """Independent DWG -> DXF transformation, cached by source content.

    Does not parse or interpret the DXF it produces; that belongs to the
    DXF -> IFCX transformation. This one only owns getting a DWG through
    the Node script and persisting the result.
    """

    def convert(self, container: Path, source: Path) -> Path:
        if source.suffix.lower() != ".dwg":
            raise ValueError(f"Not a DWG file: {source}")
        if not source.is_file():
            raise ValueError(f"Source DWG file is missing: {source}")

        destination: Path = SheetDocumentPath.converted_for(container, source)
        if destination.is_file():
            return destination

        destination.parent.mkdir(parents=True, exist_ok=True)
        DwgNodeScript.convert(source, destination)

        return destination
