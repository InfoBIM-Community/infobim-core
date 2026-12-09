from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.element import IfcElementEntity
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class IfcElementFoundCapability(TransactionCapability):
    """
    Finds the element to federate inside the IFC model it is asked in.

    The model is the one ``--ifc-model-path`` names, as a path or relative to
    the project, and the element is the one with the GlobalId. An element
    that the model does not hold, a model that is not a file, and a GlobalId
    that is not the one of an IfcElement are errors that say so: nothing is
    federated from a model the element cannot be found in.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_element_found"
        ),
        version="1.0.0",
        name="IFC Element Found",
        description="Find the IfcElement with the GlobalId in the IFC model.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "element", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IFC element was found in the model."},
            "debug_entry": {"en": "Looking for the IFC element in the model."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_ELEMENT_FOUND.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_ELEMENT_FOUND.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        requested: Path = Path(str(RequiredParameter.of(context, "ifc_model_path")))
        guid: str = str(RequiredParameter.of(context, "ifc_element_guid"))

        located: Optional[Tuple[Path, Any, Any]] = IfcElementEntity.locate(project_path, guid, requested)
        if located is None:
            raise LookupError(f"The model {requested} holds no IFC element with the GlobalId {guid}.")

        model_path, _, element = located
        if not element.is_a("IfcElement"):
            raise LookupError(f"The entity {guid} of the model {model_path.name} is an {element.is_a()}, not an IfcElement.")
        context.set_parameter_value("ifc_element_model_path", str(model_path))
        context.set_parameter_value("ifc_element_class", str(element.is_a()))

        return {
            "resulting_state": IfcElementFederateProcessState.IFC_ELEMENT_FOUND,
            "ifc_element_model_path": str(model_path),
            "ifc_element_guid": guid,
            "ifc_element_class": str(element.is_a()),
        }
