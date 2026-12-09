from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Set

from brasidatacenter.tool.adapter.kind_search import kind_bindings
from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.ifc.adapter.element import IfcElementEntity
from infobim.ifc.adapter.models import IfcProjectModels
from infobim.project.adapter.contract import ProjectGuard


class ProjectKindListCommand(CliCommandPort):
    """
    List the IFC elements of a project that are of a kind of the AECO taxonomy: ``infobim project --kind <identifier> --list``.

    The ontologies bind a kind (a door, a fire door) to the IFC classes its elements have, to the predefined type they carry when
    the binding names one, and to the properties an element must have, with a value, to be of the kind (a fire door is a door that
    has ``Pset_DoorCommon.FireRating``). The elements of those classes in the IFC models the project declares, that satisfy the
    binding, are answered in the shape of the listing of the entities of a container. Reading IFC needs ``ifcopenshell``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_kind_list",
        logical_component="project",
        description="List the IFC elements of an InfoBIM project that are of a kind of the AECO taxonomy.",
        arguments=[
            {
                "accepts": ["--global-id"],
                "valued": True,
                "parameter": "global_id",
                "description": (
                    "Select the project by the GlobalId carried by its IfcProject. When omitted, resolve the project from "
                    "the current working directory."
                ),
                "type": "str",
            },
            {
                "accepts": ["--kind"],
                "valued": True,
                "parameter": "kind_id",
                "description": "The identifier of the kind in the AECO taxonomy, such as Porta.",
                "type": "str",
            },
            {
                "accepts": ["--list"],
                "description": "List the elements of the project that are of the kind.",
                "usage": "infobim project --kind <identifier> --list [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    LIST_FLAG: ClassVar[str] = "--list"
    KIND_FLAG: ClassVar[str] = "--kind"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"
    KIND_KEY: ClassVar[str] = "kind_id"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """
        Match the listing of the elements of a kind at the CLI routing stage.
        """
        if not args or args[0] != ProjectKindListCommand.COMPONENT:
            return False

        return ProjectKindListCommand._matches(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        """
        Check if the command is valid.
        Returns True if the command is valid, False otherwise.
        """
        if not self._matches(self._request.command_args):
            return False

        project_path: Any = self._request.context.get_parameter_value(self.PROJECT_PATH_KEY)
        if not isinstance(project_path, str) or not project_path.strip():
            return False

        ProjectGuard.guard(
            Path(project_path).expanduser().resolve(),
            self._request.context.root_path,
        )

        return True

    def run(self) -> CommandResponse:
        """
        Read the elements of the kind in the models of the project.

        Raises:
            LookupError: the kind is not in the taxonomy or is bound to no IFC class, or the project's RO-Crate cannot be read.
            RuntimeError: ifcopenshell, which reading an IFC model needs, is not installed.
        """
        try:
            import ifcopenshell
            import ifcopenshell.util.element
        except ModuleNotFoundError as error:
            if error.name != "ifcopenshell":
                raise
            raise RuntimeError("Reading IFC models needs ifcopenshell, which is not installed here.") from error

        context: Any = self._request.context
        project_path: Path = Path(str(context.get_parameter_value(self.PROJECT_PATH_KEY))).expanduser().resolve()
        kind: str = str(context.get_parameter_value(self.KIND_KEY))
        bindings: List[Dict[str, Any]] = kind_bindings(kind)
        models: Optional[List[Path]] = IfcProjectModels.paths(project_path)
        if models is None:
            raise LookupError("The project's RO-Crate could not be read.")

        datasets: List[Dict[str, Any]] = []
        for model_path in sorted(models):
            model: Any = ifcopenshell.open(str(model_path))
            elements: List[Any] = []
            seen: Set[str] = set()
            for binding in bindings:
                for element in model.by_type(binding["class"]):
                    if element.GlobalId in seen or not self._satisfies(element, binding, ifcopenshell.util.element):
                        continue
                    seen.add(element.GlobalId)
                    elements.append(element)
            if elements:
                datasets.append(IfcElementEntity.dataset(project_path, model_path, model, elements, detailed=False))

        count: int = sum(len(dataset["entities"]) for dataset in datasets)
        return CommandResponse(
            title="Container Entities",
            description=f"{count} IFC element(s) of the kind {kind} in the models of the project.",
            content={"datasets": datasets},
        )

    @staticmethod
    def _satisfies(element: Any, binding: Dict[str, Any], util: Any) -> bool:
        """
        Whether the element has the predefined type the binding names, and each property it requires, with a value. An element
        whose predefined type is not defined (the class has none in its schema, as the IfcDoor of IFC2X3, or it is empty or
        NOTDEFINED) is of the kind only when the binding says it is the plain kind of the class (``when_undefined``).
        """
        if binding["predefined"] is not None:
            names: List[str] = [element.attribute_name(at) for at in range(len(element))]
            declared: Any = element.PredefinedType if "PredefinedType" in names else None
            if declared is None or declared == "NOTDEFINED":
                if not binding["when_undefined"]:
                    return False
            elif declared != binding["predefined"]:
                return False

        if not binding["properties"]:
            return True

        property_sets: Dict[str, Dict[str, Any]] = util.get_psets(element)
        for required in binding["properties"]:
            set_name, _, property_name = required.partition(".")
            value: Any = property_sets.get(set_name, {}).get(property_name)
            if value is None or (isinstance(value, str) and not value.strip()):
                return False

        return True

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """
        Report whether these scoped args are --list, with --kind and a value, and optionally --global-id with a value, in any
        order and none repeated.
        """
        remaining: List[str] = list(scoped_args)
        if remaining.count(ProjectKindListCommand.LIST_FLAG) != 1:
            return False
        remaining.remove(ProjectKindListCommand.LIST_FLAG)

        if len(remaining) % 2 != 0:
            return False
        flags: List[str] = remaining[0::2]
        values: List[str] = remaining[1::2]
        if len(set(flags)) != len(flags) or ProjectKindListCommand.KIND_FLAG not in flags:
            return False
        if any(flag not in (ProjectKindListCommand.SELECTOR_FLAG, ProjectKindListCommand.KIND_FLAG) for flag in flags):
            return False

        return all(value.strip() and not value.startswith("--") for value in values)
