from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.drawing.adapter.sheet_index import DrawingSheetIndex
from infobim.drawing.plugin.machine.sheet_create.state import SheetCreateProcessState


class SheetIndexedCapability(TransactionCapability):
    METADATA: CapabilityMetadata = CapabilityMetadata(
        id="org.infobim.drawing.plugin.capability.transformation.target.sheet_indexed",
        version="1.0.0",
        name="Sheet Indexed",
        description="Confirm the new drawing sheet is in the index of federated sheets.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "drawing", "sheet"],
        supported_languages=["en", "pt-br"],
        log_message={"info": {"en": "The sheet is indexed."}, "debug_entry": {"en": "Confirming the sheet is in the index of federated sheets."}},
    )

    def label(self, lang: str = "en") -> str:
        return "Sheet Indexed"

    def description(self, lang: str = "en") -> str:
        return self.metadata.description

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        guid: str = RequiredParameter.of(context, "sheet_guid")
        entry: Dict[str, Any] = DrawingSheetIndex.get(project_path, guid)
        sheet: Any = context.get_parameter_value("drawing_sheet")
        if not isinstance(sheet, dict):
            raise LookupError("The state that wrote the sheet did not leave the sheet.")
        return {"resulting_state": SheetCreateProcessState.SHEET_INDEXED, "sheet": sheet, "entry": entry}
