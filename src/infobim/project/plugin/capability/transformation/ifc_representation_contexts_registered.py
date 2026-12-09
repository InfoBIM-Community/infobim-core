from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.project_contexts import IfcProjectContexts
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class IfcRepresentationContextsRegisteredCapability(TransactionCapability):
    """
    Registers in the IfcProject of the new IFC file the representation contexts the representation of the element brought.

    The contexts are the ones the representation was copied with. The IfcProject lists the ones that are not subcontexts
    of another, and the file is written again only when there is one it did not list. An element copied with no
    representation brought none, and there is nothing to register.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_representation_contexts_registered"
        ),
        version="1.0.0",
        name="IFC Representation Contexts Registered",
        description="Register in the IfcProject of the new IFC file the representation contexts of the element.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "representation-context", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The representation contexts were registered in the IfcProject."},
            "debug_entry": {"en": "Registering the representation contexts in the IfcProject."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_REPRESENTATION_CONTEXTS_REGISTERED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_REPRESENTATION_CONTEXTS_REGISTERED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        import ifcopenshell

        federated_path: Path = Path(str(RequiredParameter.of(context, "federated_ifc_path")))
        federated: Any = ifcopenshell.open(str(federated_path))
        registered: List[Any] = IfcProjectContexts.register(federated)
        if registered:
            federated.write(str(federated_path))

        names: List[str] = [f"{item.ContextType or ''}".strip() for item in registered]
        context.set_parameter_value("ifc_representation_contexts_registered", names)

        return {
            "resulting_state": IfcElementFederateProcessState.IFC_REPRESENTATION_CONTEXTS_REGISTERED,
            "federated_ifc_path": str(federated_path),
            "ifc_representation_contexts_registered": names,
        }
