from pathlib import Path
from typing import Any, Dict, List, Tuple

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.element_copy import IfcElementCopy
from infobim.ifc.adapter.readonly_model import IfcReadonlyModel
from infobim.ifc.adapter.triple_model import IfcModelFromTriples
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class IfcElementCopiedCapability(TransactionCapability):
    """
    Copies the element, with its attributes, to a new IFC file of the federation directory.

    The file is named by the GlobalId of the element. It is made by ``IfcModelFromTriples`` from what the project says
    in ``payload/triple`` (the IfcProject and its units), in the schema of the model the element is in, and the element
    is copied into it with every attribute that is not a reference to another entity. Federating the element again makes
    the file again: it is a result of the triples and of the element, and nothing else.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_element_copied"
        ),
        version="1.0.0",
        name="IFC Element Copied",
        description="Copy the IFC element, with its attributes, to a new IFC file of the federation directory.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "element", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The IFC element was copied to the federation directory."},
            "debug_entry": {"en": "Copying the IFC element to the federation directory."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_ELEMENT_COPIED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_ELEMENT_COPIED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        model_path: Path = Path(str(RequiredParameter.of(context, "ifc_element_model_path")))
        guid: str = str(RequiredParameter.of(context, "ifc_element_guid"))
        directory: Path = Path(str(RequiredParameter.of(context, "federated_directory_path")))

        source: Any = IfcReadonlyModel.open(model_path)
        element: Any = source.by_guid(guid)
        federated: Any = IfcModelFromTriples().create(project_path, str(source.schema_identifier))
        copy: Tuple[Any, List[str], List[str]] = IfcElementCopy.copy(element, federated)

        target: Path = directory / f"{guid}.ifc"
        federated.write(str(target))

        context.set_parameter_value("federated_ifc_path", str(target))
        context.set_parameter_value("ifc_attributes_copied", copy[1])
        context.set_parameter_value("ifc_attributes_left_out", copy[2])

        return {
            "resulting_state": IfcElementFederateProcessState.IFC_ELEMENT_COPIED,
            "federated_ifc_path": str(target),
            "ifc_attributes_copied": copy[1],
            "ifc_attributes_left_out": copy[2],
        }
