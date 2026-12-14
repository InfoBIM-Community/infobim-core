from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.container.plugin.command import entity_update as ontobdc_entity_update

from infobim.ifc.adapter.element import IfcElementEntity
from infobim.ifc.adapter.project_descriptor import IfcProjectDescriptor
from infobim.ifc.adapter.project_units import IfcProjectUnits
from infobim.project.adapter.contract import ProjectGuard


class IfcUnitsCommand(CliCommandPort):
    """
    List, or change, the units of the IfcProject of a project, by its GlobalId.

    The IfcProject is not in an IFC file: it is in the descriptor of the project, which is the dataset ``.__infobim__``, so
    ``--ifc-model-path`` names it. ``--units`` alone lists a field for each type of unit of IFC, with the unit the project has of the
    type (no value when it has none) and the units it can be given; with ``--update`` it changes them: the changes are a JSON object, or
    ``name=value`` pairs, of the type of unit and the symbol of the unit (``mm``, ``ft``, ``m²``), and an empty text leaves the project with no
    unit of the type. The descriptor is written only when a unit changed, and only the units that changed are written: the others stay as
    they are. Reading IFC needs ``ifcopenshell``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="ifc_units",
        logical_component="ifc",
        description="List, or change, the units of the IfcProject of an InfoBIM project by its GlobalId.",
        arguments=[
            {
                "accepts": ["--global-id"],
                "valued": True,
                "parameter": "global_id",
                "description": (
                    "Select the project by the GlobalId carried by its "
                    "IfcProject. When omitted, resolve the project from the "
                    "current working directory."
                ),
                "type": "str",
            },
            {
                "accepts": ["--guid"],
                "valued": True,
                "parameter": "ifc_element_guid",
                "description": "The GlobalId of the IfcProject whose units are listed or changed.",
                "type": "str",
            },
            {
                "accepts": ["--ifc-model-path"],
                "valued": True,
                "parameter": "ifc_model_path",
                "description": "The dataset of the IfcProject of the project, `.__infobim__`: the units are the ones of the descriptor of the project.",
                "type": "Path",
            },
            {
                "accepts": ["--units"],
                "description": (
                    "List the units of the IfcProject: a field for each type of unit of IFC, with the unit the project has of it, "
                    "no value when it has none, and the units it can be given."
                ),
                "usage": "infobim ifc --guid <project-global-id> --ifc-model-path .__infobim__ --units [--global-id <project-global-id>]",
            },
            {
                "accepts": ["--update"],
                "valued": True,
                "parameter": "ifc_units_update_source",
                "description": (
                    "With --units, the units to change: a JSON object, or name=value pairs, of the type of unit and the symbol of its "
                    "unit. An empty text leaves the project with no unit of the type."
                ),
                "type": "str",
                "usage": (
                    "infobim ifc --guid <project-global-id> --ifc-model-path .__infobim__ --units --update '<units as JSON>' "
                    "[--global-id <project-global-id>]"
                ),
            },
        ],
    )

    COMPONENT: ClassVar[str] = "ifc"
    UNITS_FLAG: ClassVar[str] = "--units"
    UPDATE_FLAG: ClassVar[str] = "--update"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    GUID_FLAG: ClassVar[str] = "--guid"
    MODEL_PATH_FLAG: ClassVar[str] = "--ifc-model-path"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"
    GUID_KEY: ClassVar[str] = "ifc_element_guid"
    MODEL_PATH_KEY: ClassVar[str] = "ifc_model_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """
        Match the listing, or the change, of the units of the IfcProject at the CLI routing stage.
        """
        if not args or args[0] != IfcUnitsCommand.COMPONENT:
            return False

        return IfcUnitsCommand._matches(args[1:])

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
        List the units of the IfcProject, or change them and write the descriptor of the project when one changed.

        Raises:
            ValueError: the model is not the dataset of the IfcProject, the entity is not the IfcProject, or a change names a type
                of unit the project has no unit of, or a symbol that is not the one of a unit of the type.
            LookupError: the project has no IfcProject with the GlobalId, or it has more than one unit of a type.
        """
        context: Any = self._request.context
        project_path: Path = Path(str(context.get_parameter_value(self.PROJECT_PATH_KEY))).expanduser().resolve()
        guid: str = str(context.get_parameter_value(self.GUID_KEY))
        requested: Any = context.get_parameter_value(self.MODEL_PATH_KEY)
        if not isinstance(requested, str) or not requested.strip():
            raise ValueError("The units are the ones of the IfcProject, which the descriptor of the project holds: --ifc-model-path names its dataset, .__infobim__.")

        located: Optional[Tuple[Path, Any, Any]] = IfcElementEntity.locate(project_path, guid, Path(requested))
        if located is None:
            raise LookupError(f"No entity has the GlobalId {guid} in the model {requested}.")

        path, model, project = located
        if not IfcProjectDescriptor.is_descriptor(project_path, path):
            raise ValueError(f"The units are the ones of the IfcProject, and {guid} is an {project.is_a()} of the model {path.name}.")

        flags: Optional[Dict[str, Optional[str]]] = self._flags(self._request.command_args)
        if flags is None:
            raise ValueError("The units of the IfcProject take --guid and --units, and optionally --update, --global-id and --ifc-model-path, each with a value.")

        source: Optional[str] = flags.get(self.UPDATE_FLAG)
        relative: str = path.relative_to(project_path).as_posix()
        if source is None:
            fields: List[Dict[str, Any]] = IfcProjectUnits.read(project)
            return CommandResponse(
                title="IfcProject Units",
                description=f"The IfcProject «{project.Name or guid}» has a unit for {sum(1 for field in fields if field['values'])} of {len(fields)} types of unit.",
                content={
                    "global_id": guid,
                    "model": relative,
                    "group": IfcProjectUnits.GROUP,
                    "labels": IfcProjectUnits.GROUP_LABELS,
                    "units": fields,
                },
            )

        parsed: Dict[str, Any] = ontobdc_entity_update.ContainerEntityUpdateCommand.parse(source)
        changes: Dict[str, str] = {}
        for name, value in parsed.items():
            if isinstance(value, (dict, list)):
                raise ValueError(f"The unit of {name} takes a text, not a structure.")
            changes[name] = "" if value is None else str(value)

        changed: List[str] = IfcProjectUnits.update(project_path, project, changes)
        return CommandResponse(
            title="IfcProject Units Updated",
            description=f"Changed the unit of {', '.join(changed) or 'nothing'} of the IfcProject {guid}.",
            content={"global_id": guid, "model": relative, "changed": changed},
        )

    @staticmethod
    def _flags(scoped_args: List[str]) -> Optional[Dict[str, Optional[str]]]:
        """
        The flags of the line with their values (none for --units, which takes none), or None when the line is not made of --guid and
        --units and, optionally, --update, --global-id and --ifc-model-path, each with a value, in any order and none repeated.
        """
        valued: List[str] = [
            IfcUnitsCommand.GUID_FLAG,
            IfcUnitsCommand.UPDATE_FLAG,
            IfcUnitsCommand.SELECTOR_FLAG,
            IfcUnitsCommand.MODEL_PATH_FLAG,
        ]
        flags: Dict[str, Optional[str]] = {}
        index: int = 0
        while index < len(scoped_args):
            flag: str = scoped_args[index]
            if flag in flags or (flag != IfcUnitsCommand.UNITS_FLAG and flag not in valued):
                return None
            if flag == IfcUnitsCommand.UNITS_FLAG:
                flags[flag] = None
                index += 1
                continue

            value: Optional[str] = scoped_args[index + 1] if index + 1 < len(scoped_args) else None
            if value is None or not value.strip() or value.startswith("--"):
                return None
            flags[flag] = value
            index += 2

        if IfcUnitsCommand.GUID_FLAG not in flags or IfcUnitsCommand.UNITS_FLAG not in flags:
            return None

        return flags

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """
        Report whether these scoped args are --guid with a value and --units, and optionally --update, --global-id and
        --ifc-model-path, each with a value, in any order and none repeated.
        """
        return IfcUnitsCommand._flags(scoped_args) is not None
