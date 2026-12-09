from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.file_validation import IfcFileValidation
from infobim.ifc.adapter.health_report import IfcHealthReport
from infobim.ifc.plugin.machine.ifc_model_health.state import IfcModelHealthProcessState


class IfcModelValidatedCapability(TransactionCapability):
    """
    Validates the IFC model against the schema it declares, with the EXPRESS rules of it, and keeps every issue it has.

    Unlike the federation, which stops at the first file with an issue, telling all the issues is the point of validating a model.
    Then the report of what the verifications and the validation found is written, in markdown, to payload/document of the report
    dataset of the project, which is created when the project has none.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id="org.infobim.ifc.plugin.capability.transformation.target.ifc_model_validated",
        version="1.0.0",
        name="IFC Model Validated",
        description="Validate the IFC model against its schema and the EXPRESS rules of it.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "ifc", "health", "validation"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IFC model was validated."},
            "debug_entry": {"en": "Validating the IFC model."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcModelHealthProcessState.IFC_MODEL_VALIDATED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcModelHealthProcessState.IFC_MODEL_VALIDATED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        model_path: Path = Path(str(RequiredParameter.of(context, "ifc_model_file_path")))
        issues: List[Dict[str, Any]] = IfcFileValidation.issues(model_path)
        details: List[str] = [f"{issue.get('level')}: {issue.get('message')}" for issue in issues]
        result: Dict[str, Any] = {
            "identifier": "ifc_model_validated",
            "label": "Schema and EXPRESS rules",
            "passed": not details,
            "scope": str(RequiredParameter.of(context, "ifc_model_scope")),
            "details": details,
        }
        kept: Any = context.get_parameter_value("ifc_health_results")
        if not isinstance(kept, list):
            raise ValueError("The state that finds the IFC model did not start the list of what the verifications find.")
        results: List[Dict[str, Any]] = list(kept)
        results.append(result)
        context.set_parameter_value("ifc_health_results", results)

        report: Path = IfcHealthReport.write(
            Path(RequiredParameter.of(context, "container_path")).expanduser().resolve(),
            Path(str(context.root_path)),
            str(RequiredParameter.of(context, "ifc_model_scope")),
            results,
        )

        return {
            "resulting_state": IfcModelHealthProcessState.IFC_MODEL_VALIDATED,
            "ifc_health_result": result,
            "ifc_health_report_path": str(report),
        }
