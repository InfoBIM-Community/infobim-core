from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.plugin.machine.ifc_model_health.state import IfcModelHealthProcessState


class IfcModelFoundCapability(TransactionCapability):
    """
    Finds the IFC model to check: the file ``--ifc-model-path`` names, as a path or relative to the project.

    A model that is not a file is an error that says so. It also starts the list of what the verifications find.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id="org.infobim.ifc.plugin.capability.transformation.target.ifc_model_found",
        version="1.0.0",
        name="IFC Model Found",
        description="Find the IFC model to check in the project.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "ifc", "health"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IFC model was found."},
            "debug_entry": {"en": "Looking for the IFC model."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcModelHealthProcessState.IFC_MODEL_FOUND.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcModelHealthProcessState.IFC_MODEL_FOUND.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        requested: str = str(RequiredParameter.of(context, "ifc_model_path"))

        for candidate in (Path(requested).expanduser(), project_path / requested):
            if candidate.is_file():
                model_path: Path = candidate.resolve()
                break
        else:
            raise FileNotFoundError(f"{requested} is not an IFC model file.")

        try:
            scope: str = model_path.relative_to(project_path).as_posix()
        except ValueError:
            scope = str(model_path)

        context.set_parameter_value("ifc_model_file_path", str(model_path))
        context.set_parameter_value("ifc_model_scope", scope)
        context.set_parameter_value("ifc_health_results", [])

        return {
            "resulting_state": IfcModelHealthProcessState.IFC_MODEL_FOUND,
            "ifc_model_file_path": str(model_path),
            "ifc_model_scope": scope,
        }
