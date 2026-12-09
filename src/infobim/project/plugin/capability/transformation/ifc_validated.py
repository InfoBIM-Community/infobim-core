from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.file_validation import IfcFileValidation
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class IfcValidatedCapability(TransactionCapability):
    """
    Validates the new IFC file against the schema it declares, with the EXPRESS rules of it.

    The file is valid when the validation reports no issue. Any issue stops the federation with all of them told, so a file
    that is not valid is never taken as the federation of the element.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_validated"
        ),
        version="1.0.0",
        name="IFC Validated",
        description="Validate the new IFC file against its schema and the EXPRESS rules of it.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "validation", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The new IFC file is valid."},
            "debug_entry": {"en": "Validating the new IFC file."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_VALIDATED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_VALIDATED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        federated_path: Path = Path(str(RequiredParameter.of(context, "federated_ifc_path")))
        IfcFileValidation.check(federated_path)

        context.set_parameter_value("ifc_validated", True)

        return {
            "resulting_state": IfcElementFederateProcessState.IFC_VALIDATED,
            "federated_ifc_path": str(federated_path),
            "ifc_validated": True,
        }
