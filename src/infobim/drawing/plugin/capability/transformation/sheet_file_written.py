from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.drawing.adapter.drawing_sheet import DrawingSheet
from infobim.drawing.plugin.machine.sheet_create.state import SheetCreateProcessState


class SheetFileWrittenCapability(TransactionCapability):
    METADATA: CapabilityMetadata = CapabilityMetadata(
        id="org.infobim.drawing.plugin.capability.transformation.target.sheet_file_written",
        version="1.0.0",
        name="Sheet File Written",
        description="Write the federated IFC file of a drawing sheet created from a template.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "drawing", "sheet"],
        supported_languages=["en", "pt-br"],
        log_message={"info": {"en": "The IFC file of the sheet is written."}, "debug_entry": {"en": "Writing the federated IFC file of the sheet."}},
    )

    def label(self, lang: str = "en") -> str:
        return "Sheet File Written"

    def description(self, lang: str = "en") -> str:
        return self.metadata.description

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        sheet: Dict[str, Any] = DrawingSheet.create(
            project_path,
            RequiredParameter.of(context, "sheet_template_id"),
            RequiredParameter.of(context, "sheet_number"),
            RequiredParameter.of(context, "sheet_title"),
            RequiredParameter.of(context, "sheet_discipline"),
            RequiredParameter.of(context, "sheet_revision"),
            RequiredParameter.of(context, "sheet_scale"),
        )
        context.set_parameter_value("sheet_guid", sheet["guid"])
        context.set_parameter_value("drawing_sheet", sheet)
        return {"resulting_state": SheetCreateProcessState.SHEET_FILE_WRITTEN, "sheet": sheet}
