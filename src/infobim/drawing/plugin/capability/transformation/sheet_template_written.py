from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.drawing.adapter.sheet_template import SheetTemplateStore
from infobim.drawing.plugin.machine.sheet_template_register.state import SheetTemplateRegisterProcessState


class SheetTemplateWrittenCapability(TransactionCapability):
    METADATA: CapabilityMetadata = CapabilityMetadata(
        id="org.infobim.drawing.plugin.capability.transformation.target.sheet_template_written",
        version="1.0.0",
        name="Sheet Template Written",
        description="Read the ATTDEF tags of the DXF and write the SheetTemplate entity.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "drawing", "sheet", "template"],
        supported_languages=["en", "pt-br"],
        log_message={"info": {"en": "The sheet template is registered."}, "debug_entry": {"en": "Writing the sheet template entity."}},
    )

    def label(self, lang: str = "en") -> str:
        return "Sheet Template Written"

    def description(self, lang: str = "en") -> str:
        return self.metadata.description

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        drawing: Path = Path(RequiredParameter.of(context, "sheet_template_drawing")).expanduser()
        if not drawing.is_absolute():
            drawing = (project_path / drawing).resolve()
        record: Dict[str, Any] = SheetTemplateStore.register(
            project_path,
            context.root_path,
            drawing,
            RequiredParameter.of(context, "sheet_template_name"),
            RequiredParameter.of(context, "sheet_template_paper_size"),
        )
        context.set_parameter_value("sheet_template", record)
        return {"resulting_state": SheetTemplateRegisterProcessState.SHEET_TEMPLATE_WRITTEN, "template": record}
