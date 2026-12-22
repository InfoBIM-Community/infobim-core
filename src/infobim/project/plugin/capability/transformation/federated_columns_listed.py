from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.class_description import IfcClassDescription
from infobim.ifc.adapter.element_classes import IfcElementClasses
from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.project.plugin.machine.federated_columns.state import FederatedColumnsProcessState


class ProjectFederatedColumnsListedCapability(TransactionCapability):
    """
    Lists the property sets, and the properties of each, that apply to the IFC class (``ifc_class``) in the project (``container_path``): the columns a table of
    its federated elements can add. The schema is the one of the federated elements of the class, or, when there is none, the one the project declares.

    Raises:
        LookupError: the class is not one an element can be made of in the schema of the project.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "federated_columns_listed"
        ),
        version="1.0.0",
        name="Federated Columns Listed",
        description="List the property sets and properties a table of an IFC class can add as columns.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "federated", "columns", "ifc"],
        supported_languages=["en", "pt-br"],
        input_schema={"properties": {}},
        output_schema={"properties": {}},
        log_message={
            "info": {"en": "The columns of the IFC class were listed."},
            "debug_entry": {"en": "Listing the columns of the IFC class."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return FederatedColumnsProcessState.FEDERATED_COLUMNS_LISTED.label(lang)

    def description(self, lang: str = "en") -> str:
        return FederatedColumnsProcessState.FEDERATED_COLUMNS_LISTED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        import ifcopenshell

        project_path: Path = Path(str(RequiredParameter.of(context, "container_path"))).expanduser().resolve()
        ifc_class: str = RequiredParameter.of(context, "ifc_class")
        entries: List[Dict[str, Any]] = [
            entry for entry in IfcElementIndex.read(project_path) if entry["ifc_class"] == ifc_class and entry["layout"] is None
        ]
        if entries:
            schema: str = str(ifcopenshell.open(str(project_path / entries[0]["file"])).schema)
        else:
            # No file of the class says the schema: it is the one the project declares, and the class must be one an element can be made of in it.
            schema = IfcElementClasses.schema_of(project_path)
            IfcElementClasses.require(schema, ifc_class)
        description: Dict[str, Any] = IfcClassDescription.read(ifc_class, schema)
        sets: List[Dict[str, Any]] = [
            {
                "name": item["name"],
                "labels": item["labels"],
                "properties": [{"name": prop["name"], "labels": prop["labels"]} for prop in item["properties"]],
            }
            for item in description["property_sets"]
        ]
        columns: Dict[str, Any] = {"ifc_class": ifc_class, "sets": sets}
        context.set_parameter_value("federated_columns", columns)

        return {
            "resulting_state": FederatedColumnsProcessState.FEDERATED_COLUMNS_LISTED,
            "federated_columns": columns,
        }
