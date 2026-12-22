from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.class_description import IfcClassDescription
from infobim.ifc.plugin.machine.ifc_class_describe.state import IfcClassDescribeProcessState


class IfcClassDescribedCapability(TransactionCapability):
    """
    Reads the IFC class (``ifc_class``) in the schema (``ifc_schema``): the attributes it has, each with its type and the class that declares it, and the property sets and quantity sets
    that apply to it, with their properties (see ``IfcClassDescription``). It needs no model: it is read from the schema and from the templates of ``ifcopenshell``.

    Raises:
        LookupError: the schema or the class is not known.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.ifc.plugin.capability.transformation.target."
            "ifc_class_described"
        ),
        version="1.0.0",
        name="IFC Class Described",
        description="Read an IFC class in a schema: its attributes and the property sets and quantity sets that apply to it.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "ifc", "schema", "class", "describe"],
        supported_languages=["en", "pt-br"],
        input_schema={"properties": {}},
        output_schema={"properties": {}},
        log_message={
            "info": {"en": "The IFC class was described."},
            "debug_entry": {"en": "Describing the IFC class."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcClassDescribeProcessState.IFC_CLASS_DESCRIBED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcClassDescribeProcessState.IFC_CLASS_DESCRIBED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        ifc_class: str = RequiredParameter.of(context, "ifc_class")
        schema: str = RequiredParameter.of(context, "ifc_schema")
        description: Dict[str, Any] = IfcClassDescription.read(ifc_class, schema)
        context.set_parameter_value("ifc_class_description", description)

        return {
            "resulting_state": IfcClassDescribeProcessState.IFC_CLASS_DESCRIBED,
            "ifc_class_description": description,
        }
