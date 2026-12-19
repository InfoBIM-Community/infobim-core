from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.container.adapter.entity_facade import EntityFacadeLocator

from infobim.ifc.adapter.element import IfcElementEntity
from infobim.ifc.adapter.element_classes import IfcElementClasses
from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.ifc.adapter.element_property_sets import IfcElementPropertySets
from infobim.ifc.adapter.term_labels import IfcTermLabels
from infobim.project.adapter.contract import ProjectGuard
from infobim.project.adapter.spreadsheet_dictionary import SpreadsheetDictionary


class ProjectFederatedEntitiesCommand(CliCommandPort):
    """
    List the federated elements of one IFC class as a group of entities, the shape the tables of the application read.

    The group is ``federated:<IfcClass>``, of the entity type IfcElement, named in each language as the IFC dictionary names the class (``labels``), and each element is an
    entity whose fields are the ones the facade of IfcElement names ``FIELDS``, with the names the facade gives each by language
    (``labels``), so a table of the group is headed, ordered and translated by the facade. The values are read from the file
    of the federation that holds the element, which is where an edit is written, and the layouts of drawings are not elements
    of a class and are left out. With no federated element of the class the group has no entity, when the class is one an
    element can be made of in the schema of the project (``infobim project --federate-new --list``), and the command fails
    when it is not.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_federated_entities",
        logical_component="project",
        description="List the federated elements of an IFC class as a group of entities.",
        arguments=[
            {
                "accepts": ["--global-id"],
                "valued": True,
                "parameter": "global_id",
                "description": (
                    "Select the project by the GlobalId carried by its "
                    "IfcProject or by the container storage identifier. "
                    "When omitted, resolve the project from the current "
                    "working directory."
                ),
                "type": "str",
            },
            {
                "accepts": ["--ifc-class"],
                "valued": True,
                "parameter": "ifc_class",
                "description": "The IFC class of the elements, such as IfcWall.",
                "type": "str",
            },
            {
                "accepts": ["--federated-entities"],
                "description": "List the federated elements of an IFC class as a group of entities.",
                "usage": "infobim project --federated-entities --ifc-class <IfcClass> [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    ENTITIES_FLAG: ClassVar[str] = "--federated-entities"
    CLASS_FLAG: ClassVar[str] = "--ifc-class"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"
    CLASS_KEY: ClassVar[str] = "ifc_class"
    #: The fields of each entity, by the field of the facade of IfcElement, and whether a table can change them.
    FIELDS: ClassVar[Dict[str, bool]] = {"global_id": False, "name": True, "tag": True}
    GROUP_PREFIX: ClassVar[str] = "federated:"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the listing of a class at the CLI routing stage."""
        if not args or args[0] != ProjectFederatedEntitiesCommand.COMPONENT:
            return False

        return ProjectFederatedEntitiesCommand._matches(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        """Check that the arguments are the listing and that the project they select is an InfoBIM project."""
        if not self._matches(self._request.command_args):
            return False

        project_path: Any = self._request.context.get_parameter_value(self.PROJECT_PATH_KEY)
        if not isinstance(project_path, str) or not project_path.strip():
            return False

        ProjectGuard.guard(Path(project_path).expanduser().resolve(), self._request.context.root_path)

        return True

    def run(self) -> CommandResponse:
        """
        The group of the federated elements of the class, one entity for each element, with the fields named by the facade.

        Raises:
            LookupError: see ``group_of``.
        """
        project_path: Path = Path(str(self._request.context.get_parameter_value(self.PROJECT_PATH_KEY))).expanduser().resolve()
        ifc_class: str = str(self._request.context.get_parameter_value(self.CLASS_KEY))
        group: Dict[str, Any] = self.group_of(project_path, ifc_class)

        return CommandResponse(
            title="Federated Entities",
            description=f"The class {ifc_class} has {len(group['items'])} federated element(s) in «{project_path.name}».",
            content={"group": group},
        )

    @staticmethod
    def group_of(project_path: Path, ifc_class: str) -> Dict[str, Any]:
        """
        The group of the federated elements of the class, one entity for each element, with the fields named by the facade.

        Raises:
            LookupError: the federation has no element of the class, and the class is not one an element can be made of in the schema of the project; or the facade has no field of a column.
        """
        import ifcopenshell

        entries: List[Dict[str, Any]] = [
            entry for entry in IfcElementIndex.read(project_path) if entry["ifc_class"] == ifc_class and entry["layout"] is None
        ]

        schema: str = ""
        values: List[Dict[str, str]] = []
        set_fields: List[List[Dict[str, Any]]] = []
        for entry in sorted(entries, key=lambda item: item["guid"]):
            model: Any = ifcopenshell.open(str(project_path / entry["file"]))
            schema = str(model.schema)
            element: Any = model.by_guid(entry["guid"])
            directory: Path = (project_path / entry["file"]).parent
            values.append({
                "global_id": str(element.GlobalId),
                "name": str(element.Name or ""),
                "tag": str(getattr(element, "Tag", None) or ""),
            })
            units: Dict[str, Dict[str, Optional[str]]] = SpreadsheetDictionary.units_of(element, directory)
            set_fields.append([
                {
                    "name": prop["name"],
                    "labels": prop["labels"],
                    "group": property_set["name"],
                    "groupLabels": property_set["labels"],
                    "editable": True,
                    "values": prop["values"],
                    "unit": units[property_set["name"]][prop["name"]],
                }
                for property_set in IfcElementPropertySets.read_federated(element, directory)
                for prop in property_set["properties"]
                if prop["values"]
            ])
        if not entries:
            # No file of the class says the schema: it is the one the project declares, and the class must be one an element can be made of in it.
            schema = IfcElementClasses.schema_of(project_path)
            IfcElementClasses.require(schema, ifc_class)

        element_iri: str = IfcElementEntity.ELEMENT_IRIS["IFC4X3" if schema.upper().startswith("IFC4X3") else "IFC4"]
        facade: Any = EntityFacadeLocator.of(element_iri)
        facade_fields: Dict[str, Any] = {field.identifier: field for field in facade.fields}
        missing: List[str] = [name for name in ProjectFederatedEntitiesCommand.FIELDS if name not in facade_fields]
        if missing:
            raise LookupError(f"The facade of IfcElement has no field {', '.join(missing)}.")
        items: List[Dict[str, Any]] = [
            {
                "id": value["global_id"],
                "name": value["name"],
                "type": IfcElementEntity.TYPE,
                "fields": [
                    {
                        "name": name,
                        "labels": dict(facade_fields[name].labels),
                        "editable": editable,
                        "values": [value[name]] if value[name] else [],
                    }
                    for name, editable in ProjectFederatedEntitiesCommand.FIELDS.items()
                ] + extra,
            }
            for value, extra in zip(values, set_fields)
        ]
        group: Dict[str, Any] = {"id": f"{ProjectFederatedEntitiesCommand.GROUP_PREFIX}{ifc_class}", "title": ifc_class, "entityTypes": [IfcElementEntity.TYPE], "labels": IfcTermLabels.of_kind("class", ifc_class), "items": items, "addable": True, "addableColumns": True}

        return group

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are --federated-entities and --ifc-class with a value, and optionally --global-id with a value."""
        remaining: List[str] = list(scoped_args)
        if remaining.count(ProjectFederatedEntitiesCommand.ENTITIES_FLAG) != 1:
            return False
        remaining.remove(ProjectFederatedEntitiesCommand.ENTITIES_FLAG)
        if len(remaining) % 2 != 0:
            return False
        flags: List[str] = remaining[0::2]
        values: List[str] = remaining[1::2]
        if len(set(flags)) != len(flags) or ProjectFederatedEntitiesCommand.CLASS_FLAG not in flags:
            return False
        if any(flag not in (ProjectFederatedEntitiesCommand.CLASS_FLAG, ProjectFederatedEntitiesCommand.SELECTOR_FLAG) for flag in flags):
            return False

        return all(value.strip() and not value.startswith("--") for value in values)
