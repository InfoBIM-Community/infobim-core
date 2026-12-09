import json
from pathlib import Path
from typing import Any, ClassVar, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.project.adapter.contract import ProjectGuard
from infobim.project.adapter.federated_target import FederatedTarget


class ProjectRotateCommand(CliCommandPort):
    """
    Turn an element of a file of the federation about its own origin.

    The element, or drawing view, is named by its GlobalId, ``--guid``; the file of the
    federation that holds it is found by the indexes of the federation. ``--rotation`` is the rotation to apply, a
    3x3 matrix in row-major order, in the axes of the world; the element keeps
    its origin and has its axes turned by it. Only files of the federation
    are changed, never the original models.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_rotate",
        logical_component="project",
        description="Turn an element of a federated IFC file about its own origin.",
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
                "accepts": ["--guid"],
                "valued": True,
                "parameter": "ifc_element_guid",
                "description": "The GlobalId of the element or drawing view to turn.",
                "type": "str",
            },
            {
                "accepts": ["--rotation"],
                "valued": True,
                "parameter": "element_rotation",
                "description": "The rotation, a 3x3 matrix in row-major order as a JSON list of nine numbers.",
                "type": "str",
                "usage": (
                    "infobim project --guid <element-global-id> "
                    "--rotation '[r00, r01, r02, r10, r11, r12, r20, r21, r22]' [--global-id <project-global-id>]"
                ),
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    REQUIRED_FLAGS: ClassVar[List[str]] = ["--guid", "--rotation"]
    FLAGS: ClassVar[List[str]] = [*REQUIRED_FLAGS, "--global-id"]
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"
    TOLERANCE: ClassVar[float] = 1e-6

    @classmethod
    def accepts(cls, args: List[str]) -> bool:
        if not args or args[0] != cls.COMPONENT:
            return False

        return cls._matches(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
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
        import numpy
        import ifcopenshell
        import ifcopenshell.api
        import ifcopenshell.api.geometry
        import ifcopenshell.util.placement

        context: Any = self._request.context
        project: Path = Path(RequiredParameter.of(context, self.PROJECT_PATH_KEY)).expanduser().resolve()
        guid: str = RequiredParameter.of(context, "ifc_element_guid")
        path: Path = FederatedTarget.file_of(project, guid)
        values: Any = json.loads(RequiredParameter.of(context, "element_rotation"))
        if (
            not isinstance(values, list)
            or len(values) != 9
            or not all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in values)
        ):
            raise ValueError("The rotation is not a list of nine numbers.")
        rotation: Any = numpy.array(values, dtype=float).reshape(3, 3)
        if not (
            numpy.allclose(rotation @ rotation.T, numpy.eye(3), atol=self.TOLERANCE)
            and abs(numpy.linalg.det(rotation) - 1.0) < self.TOLERANCE
        ):
            raise ValueError("The rotation is not a rotation matrix.")

        model: Any = ifcopenshell.open(str(path))
        elements: List[Any] = [each for each in model.by_type("IfcProduct") if each.GlobalId == guid]
        if len(elements) != 1:
            raise LookupError(f"{path.name} has {len(elements)} elements {guid}, and it has to have exactly one.")
        element: Any = elements[0]
        if element.ObjectPlacement is None:
            raise ValueError(f"The element {guid} has no placement to turn.")
        matrix: Any = ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)
        turned: Any = matrix.copy()
        turned[:3, :3] = rotation @ matrix[:3, :3]
        ifcopenshell.api.run("geometry.edit_object_placement", model, product=element, matrix=turned, is_si=False)
        model.write(str(path))

        return CommandResponse(
            title="Rotated Element",
            description=f"Turned the element {guid} of {path.name}.",
            content={"ifc": str(path), "guid": guid},
        )

    @classmethod
    def _matches(cls, scoped_args: List[str]) -> bool:
        if len(scoped_args) % 2 != 0:
            return False
        flags: List[str] = scoped_args[0::2]
        values: List[str] = scoped_args[1::2]
        if len(set(flags)) != len(flags) or any(flag not in cls.FLAGS for flag in flags):
            return False
        if any(flag not in flags for flag in cls.REQUIRED_FLAGS):
            return False

        return all(value.strip() and not value.startswith("--") for value in values)
