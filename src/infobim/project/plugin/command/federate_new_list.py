from pathlib import Path
from typing import Any, ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.ifc.adapter.element_classes import IfcElementClasses
from infobim.ifc.adapter.term_labels import IfcTermLabels
from infobim.project.adapter.contract import ProjectGuard


class ProjectFederateNewListCommand(CliCommandPort):
    """
    List the classes a new element of the federation can be made of: ``infobim project --federate-new --list``.

    They are the classes of the IFC schema the project declares that are a kind of ``IfcElement`` and are not abstract, each with the
    names the IFC dictionary gives it in each language (``labels``, the ones of the elements the federation lists), and the schema
    they are of. ``infobim project --federate-new --ifc-class <class>`` makes an element of any of them, with or without one of
    the class in the federation already. The project is the one ``--global-id`` selects, or the one the current directory is in.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_federate_new_list",
        logical_component="project",
        description="List the IFC classes a new element of the federation of an InfoBIM Project can be made of.",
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
                "accepts": ["--federate-new"],
                "description": "Select the new elements of the federation of the project.",
                "usage": "infobim project --federate-new --list [--global-id <project-global-id>]",
            },
            {
                "accepts": ["--list"],
                "description": "List the IFC classes a new element of the federation can be made of.",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    NEW_FLAG: ClassVar[str] = "--federate-new"
    LIST_FLAG: ClassVar[str] = "--list"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the listing of the classes at the CLI routing stage."""
        if not args or args[0] != ProjectFederateNewListCommand.COMPONENT:
            return False

        return ProjectFederateNewListCommand._matches(args[1:])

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
        The classes of the schema of the project an element can be made of, in the order of their names.

        Raises:
            IfcProjectSchemaNotResolvedError: the project declares no IfcProject, or not one schema.
            IfcSchemaIdentifierNotRegisteredError: the reader has no identifier registered for the schema the project declares.
        """
        project_path: Path = Path(str(self._request.context.get_parameter_value(self.PROJECT_PATH_KEY))).expanduser().resolve()
        schema: str = IfcElementClasses.schema_of(project_path)
        classes: List[Dict[str, Any]] = [
            {"ifc_class": name, "labels": IfcTermLabels.of_kind("class", name)} for name in IfcElementClasses.names(schema)
        ]

        return CommandResponse(
            title="Federated Element Classes",
            description=f"{len(classes)} class(es) a new element of the federation of «{project_path.name}» can be made of, in the schema {schema}.",
            content={"schema": schema, "classes": classes},
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are --federate-new and --list, and optionally --global-id with a value."""
        remaining: List[str] = list(scoped_args)
        if remaining.count(ProjectFederateNewListCommand.NEW_FLAG) != 1 or remaining.count(ProjectFederateNewListCommand.LIST_FLAG) != 1:
            return False
        remaining.remove(ProjectFederateNewListCommand.NEW_FLAG)
        remaining.remove(ProjectFederateNewListCommand.LIST_FLAG)
        if not remaining:
            return True

        return (
            len(remaining) == 2
            and remaining[0] == ProjectFederateNewListCommand.SELECTOR_FLAG
            and bool(remaining[1].strip())
            and not remaining[1].startswith("--")
        )
