from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.drawing.adapter.sheet_template import SheetTemplateStore
from infobim.drawing.plugin.machine.sheet_template_register.state import SheetTemplateRegisterProcessState


class SheetTemplateOntologyReadyCapability(TransactionCapability):
    METADATA: CapabilityMetadata = CapabilityMetadata(
        id="org.infobim.drawing.plugin.capability.transformation.target.sheet_template_ontology_ready",
        version="1.0.0",
        name="Sheet Template Ontology Ready",
        description="Copy the SheetTemplate ontology into the project so the entity name resolves.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "drawing", "sheet", "template"],
        supported_languages=["en", "pt-br"],
        log_message={"info": {"en": "The SheetTemplate ontology is in the project."}, "debug_entry": {"en": "Copying the SheetTemplate ontology into the project."}},
    )

    def label(self, lang: str = "en") -> str:
        return "Sheet Template Ontology Ready"

    def description(self, lang: str = "en") -> str:
        return self.metadata.description

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        ontology: Path = SheetTemplateStore.install_ontology(project_path)
        context.set_parameter_value("sheet_template_ontology", str(ontology))
        return {"resulting_state": SheetTemplateRegisterProcessState.SHEET_TEMPLATE_ONTOLOGY_READY}
