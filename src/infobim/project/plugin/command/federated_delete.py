from pathlib import Path
from typing import Any, ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.ifc.adapter.storey_index import IfcStoreyIndex
from infobim.ifc.adapter.storey_index import IfcStoreyIndex
from infobim.project.adapter.contract import ProjectGuard
from infobim.project.adapter.federated_target import FederatedTarget


class ProjectFederatedDeleteCommand(CliCommandPort):
    """
    Delete elements from the federation of an InfoBIM project.

    The elements are named by their GlobalIds, ``--guid``, one or several separated by commas; the file of the federation that holds each is
    found by the index of the elements. The elements are taken out of the index, which takes them out of the tree of the federation and of what is
    joined under their place, and their files of ``payload/federated`` are deleted. Nothing is deleted unless every one of them can be. A layout of a drawing is an element too: deleting it
    makes the layout not federated. Only the federation is changed: the model, or the drawing, the element was federated from is
    left as it is, and federating it again makes the element again, as it was in the original, not as it was changed in the
    federation (a move, for one). The project is the one ``--global-id`` selects, or the one the current directory is in.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_federated_delete",
        logical_component="project",
        description="Delete an element from the federation of an InfoBIM Project.",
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
                "description": "The GlobalId of the federated element, or of the annotation of the federated layout, to delete; several, separated by commas, are deleted together.",
                "type": "str",
            },
            {
                "accepts": ["--delete-federated"],
                "description": "Delete an element from the federation of the project.",
                "usage": "infobim project --delete-federated --guid <element-global-id>[,<element-global-id>...] [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    DELETE_FLAG: ClassVar[str] = "--delete-federated"
    GUID_FLAG: ClassVar[str] = "--guid"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """Match the deletion of an element of the federation at the CLI routing stage."""
        if not args or args[0] != ProjectFederatedDeleteCommand.COMPONENT:
            return False

        return ProjectFederatedDeleteCommand._matches(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        """Check that the arguments are the deletion and that the project they select is an InfoBIM project."""
        if not self._matches(self._request.command_args):
            return False

        project_path: Any = self._request.context.get_parameter_value(self.PROJECT_PATH_KEY)
        if not isinstance(project_path, str) or not project_path.strip():
            return False

        ProjectGuard.guard(Path(project_path).expanduser().resolve(), self._request.context.root_path)

        return True

    def run(self) -> CommandResponse:
        """
        Take the elements out of the index, and delete their files.

        Raises:
            LookupError: the federation has not exactly one element with one of the GlobalIds.
            ValueError: no GlobalId was given, one is given twice, or the file the index says an element is in is not an IFC file of the federation directory.
            FileNotFoundError: the file of an element is in the index and is not in the project.
        """
        context: Any = self._request.context
        project_path: Path = Path(RequiredParameter.of(context, self.PROJECT_PATH_KEY)).expanduser().resolve()
        guids: List[str] = [guid.strip() for guid in RequiredParameter.of(context, "ifc_element_guid").split(",")]
        if not all(guids) or len(set(guids)) != len(guids):
            raise ValueError(f"The GlobalIds to delete have to be one or several different ones, separated by commas: {guids}")
        # What is deleted is only what the index says is an IFC file of the federation: the checks are made before anything is.
        files: List[Path] = [FederatedTarget.file_of(project_path, guid) for guid in guids]
        entries: Dict[str, Dict[str, Any]] = {each["guid"]: each for each in IfcElementIndex.read(project_path)}
        # The index first: an element in the index whose file is gone cannot be opened, and a file the index does not have is only space on the disk.
        IfcElementIndex.remove(project_path, guids)
        IfcStoreyIndex.remove(project_path, guids)
        for file in files:
            file.unlink()

        return CommandResponse(
            title="Federated Element Deleted" if len(guids) == 1 else "Federated Elements Deleted",
            description=(
                f"The element {guids[0]} is no longer in the federation of «{project_path.name}»."
                if len(guids) == 1
                else f"{len(guids)} elements are no longer in the federation of «{project_path.name}»."
            ),
            content={
                "elements": [
                    {
                        "guid": guid,
                        "name": entries[guid]["name"],
                        "ifc_class": entries[guid]["ifc_class"],
                        "file": file.relative_to(project_path).as_posix(),
                    }
                    for guid, file in zip(guids, files)
                ],
            },
        )

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """Whether these scoped args are --delete-federated and --guid with a value, and optionally --global-id with a value."""
        remaining: List[str] = list(scoped_args)
        if remaining.count(ProjectFederatedDeleteCommand.DELETE_FLAG) != 1:
            return False
        remaining.remove(ProjectFederatedDeleteCommand.DELETE_FLAG)
        if len(remaining) % 2 != 0:
            return False
        flags: List[str] = remaining[0::2]
        values: List[str] = remaining[1::2]
        if len(set(flags)) != len(flags) or ProjectFederatedDeleteCommand.GUID_FLAG not in flags:
            return False
        if any(flag not in (ProjectFederatedDeleteCommand.GUID_FLAG, ProjectFederatedDeleteCommand.SELECTOR_FLAG) for flag in flags):
            return False

        return all(value.strip() and not value.startswith("--") for value in values)
