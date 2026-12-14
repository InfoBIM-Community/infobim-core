from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.project.plugin.machine.ifc_element_federate.machine import IfcElementFederateStateTransitionHandler
from infobim.project.plugin.machine.ifc_model_federate.state import IfcModelFederateProcessState


class IfcModelFederatedCapability(TransactionCapability):
    """
    Federates every element the state before it found, one after the other, with the machine that federates one element.
    Every element is tried; when any could not be federated the capability fails and says which, and why, after the last.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_model_federated"
        ),
        version="1.0.0",
        name="IFC Model Federated",
        description="Federate every IfcElement of the IFC model.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "model", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The elements of the IFC model were federated."},
            "debug_entry": {"en": "Federating the elements of the IFC model."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcModelFederateProcessState.IFC_MODEL_FEDERATED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcModelFederateProcessState.IFC_MODEL_FEDERATED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        guids: Any = context.get_parameter_value("ifc_model_element_guids")
        if not isinstance(guids, list):
            raise ValueError("The state that finds the elements of the model did not say which it found.")

        federated: List[str] = []
        failures: List[str] = []
        guid: str
        for guid in guids:
            context.set_parameter_value("ifc_element_guid", guid)
            try:
                IfcElementFederateStateTransitionHandler(context=context).execute()
            except Exception as error:
                failures.append(f"{guid}: {error}")
                continue
            federated.append(guid)
        if failures:
            raise RuntimeError(
                f"{len(failures)} of the {len(guids)} element(s) of the model could not be federated "
                f"({len(federated)} were): " + "; ".join(failures)
            )
        context.set_parameter_value("ifc_model_elements_federated", federated)

        return {
            "resulting_state": IfcModelFederateProcessState.IFC_MODEL_FEDERATED,
            "ifc_model_elements_federated": federated,
        }
