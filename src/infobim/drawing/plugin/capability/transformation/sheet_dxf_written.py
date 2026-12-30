from pathlib import Path
from typing import Any, Dict, Optional

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.drawing.adapter.drawing_sheet import DrawingSheet
from infobim.drawing.plugin.machine.sheet_generate.state import SheetGenerateProcessState


class SheetDxfWrittenCapability(TransactionCapability):
    METADATA: CapabilityMetadata = CapabilityMetadata(
        id="org.infobim.drawing.plugin.capability.transformation.target.sheet_dxf_written",
        version="1.0.0",
        name="Sheet DXF Written",
        description="Generate the DXF of a sheet with the title block attributes filled.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "drawing", "sheet", "dxf"],
        supported_languages=["en", "pt-br"],
        log_message={"info": {"en": "The filled DXF of the sheet is written."}, "debug_entry": {"en": "Generating the filled DXF of the sheet."}},
    )

    def label(self, lang: str = "en") -> str:
        return "Sheet DXF Written"

    def description(self, lang: str = "en") -> str:
        return self.metadata.description

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        guid: str = RequiredParameter.of(context, "sheet_guid")
        output_value: Optional[Any] = context.get_parameter_value("sheet_output")
        output: Optional[Path] = None if output_value in (None, "") else Path(str(output_value))
        sheet: Dict[str, Any] = DrawingSheet.generate(project_path, guid, output)
        context.set_parameter_value("drawing_sheet", sheet)
        return {"resulting_state": SheetGenerateProcessState.SHEET_DXF_WRITTEN, "sheet": sheet}
