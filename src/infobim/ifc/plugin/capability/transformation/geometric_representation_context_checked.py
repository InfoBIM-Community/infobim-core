from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.health import IfcModelHealthReport
from infobim.ifc.plugin.machine.ifc_model_health.state import IfcModelHealthProcessState


class GeometricRepresentationContextCheckedCapability(TransactionCapability):
    """
    Runs the verification «Geometric representation context» on the IFC model and keeps what it finds.

    The verification not holding is not an error: it is what the health check reports, with the reasons the check gives.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id="org.infobim.ifc.plugin.capability.transformation.target.geometric_representation_context_checked",
        version="1.0.0",
        name="Geometric Representation Context Checked",
        description="Run the verification «Geometric representation context» on the IFC model.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "ifc", "health"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The verification was run."},
            "debug_entry": {"en": "Running the verification."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcModelHealthProcessState.GEOMETRIC_REPRESENTATION_CONTEXT_CHECKED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcModelHealthProcessState.GEOMETRIC_REPRESENTATION_CONTEXT_CHECKED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        result: Dict[str, Any] = IfcModelHealthReport.verify(
            "geometric_representation_context_ready",
            Path(RequiredParameter.of(context, "container_path")).expanduser().resolve(),
            Path(str(RequiredParameter.of(context, "ifc_model_file_path"))),
        )
        kept: Any = context.get_parameter_value("ifc_health_results")
        if not isinstance(kept, list):
            raise ValueError("The state that finds the IFC model did not start the list of what the verifications find.")
        results: List[Dict[str, Any]] = list(kept)
        results.append(result)
        context.set_parameter_value("ifc_health_results", results)

        return {
            "resulting_state": IfcModelHealthProcessState.GEOMETRIC_REPRESENTATION_CONTEXT_CHECKED,
            "ifc_health_result": result,
        }
