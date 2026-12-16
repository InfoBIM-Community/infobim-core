from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.property_set_files import IfcPropertySetFiles
from infobim.ifc.adapter.readonly_model import IfcReadonlyModel
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class IfcPropertySetsCopiedCapability(TransactionCapability):
    """
    Copies the property sets of the element, each to an IFC file of its own, and makes the element point to them.

    The sets are the ones the element is defined by in the model it comes from. Each goes to ``<GlobalId of the set>.ifc``
    of the federation directory, and the new IFC file of the element gets, for each one, an IfcBuildingElementProxy whose
    Tag is ``refersTo#<GlobalId of the set>``, assigned to the element. An element defined by no set has nothing to copy, and
    the file of the element is left as it is.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "ifc_property_sets_copied"
        ),
        version="1.0.0",
        name="IFC Property Sets Copied",
        description="Copy the property sets of the element, each to an IFC file of its own, and make the element point to them.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "property-set", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The property sets were copied, each to a file of its own."},
            "debug_entry": {"en": "Copying the property sets of the element."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_PROPERTY_SETS_COPIED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.IFC_PROPERTY_SETS_COPIED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        import ifcopenshell

        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        source_path: Path = Path(str(RequiredParameter.of(context, "ifc_element_model_path")))
        guid: str = str(RequiredParameter.of(context, "ifc_element_guid"))
        federated_path: Path = Path(str(RequiredParameter.of(context, "federated_ifc_path")))

        source: Any = IfcReadonlyModel.open(source_path)
        element: Any = source.by_guid(guid)
        definitions: List[Any] = IfcPropertySetFiles.referenced(element)

        files: List[Dict[str, str]] = [
            {
                "global_id": str(definition.GlobalId),
                "name": str(definition.Name or ""),
                "path": str(IfcPropertySetFiles.write(project_path, str(source.schema_identifier), definition, federated_path.parent)),
            }
            for definition in definitions
        ]

        if files:
            federated: Any = ifcopenshell.open(str(federated_path))
            IfcPropertySetFiles.point(federated, federated.by_guid(guid), [item["global_id"] for item in files])
            federated.write(str(federated_path))

        context.set_parameter_value("ifc_property_set_files", files)

        return {
            "resulting_state": IfcElementFederateProcessState.IFC_PROPERTY_SETS_COPIED,
            "ifc_property_set_files": files,
        }
