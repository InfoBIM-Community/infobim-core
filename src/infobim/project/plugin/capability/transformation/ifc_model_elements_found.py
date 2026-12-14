from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.project.plugin.machine.ifc_model_federate.state import IfcModelFederateProcessState


class IfcModelElementsFoundCapability(TransactionCapability):
    """
    Finds the GlobalId of every IfcElement of the IFC model to federate, which is the one ``--ifc-model-path`` names,
    as a path or relative to the project. A model that is not a file is an error that says so.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_model_elements_found"
        ),
        version="1.0.0",
        name="IFC Model Elements Found",
        description="Find the IfcElement instances of the IFC model to federate.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "model", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The elements of the IFC model were found."},
            "debug_entry": {"en": "Looking for the elements of the IFC model."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcModelFederateProcessState.IFC_MODEL_ELEMENTS_FOUND.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcModelFederateProcessState.IFC_MODEL_ELEMENTS_FOUND.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        try:
            import ifcopenshell
        except ModuleNotFoundError as error:
            if error.name != "ifcopenshell":
                raise
            raise RuntimeError("Reading IFC models needs ifcopenshell, which is not installed here.") from error

        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        requested: Path = Path(str(RequiredParameter.of(context, "ifc_model_path"))).expanduser()
        model_path: Path = requested if requested.is_absolute() else project_path / requested
        if not model_path.is_file():
            raise FileNotFoundError(f"The IFC model {requested} is not a file of the project «{project_path.name}».")

        guids: List[str] = sorted(str(element.GlobalId) for element in ifcopenshell.open(str(model_path)).by_type("IfcElement"))
        context.set_parameter_value("ifc_model_element_guids", guids)
        context.set_parameter_value("ifc_model_path", str(model_path))

        return {
            "resulting_state": IfcModelFederateProcessState.IFC_MODEL_ELEMENTS_FOUND,
            "ifc_model_element_guids": guids,
        }
