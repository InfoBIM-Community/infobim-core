from typing import Any, ClassVar, Dict, List

from brasidatacenter.tool.adapter.kind_search import named_kinds
from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse


class ContextKindInspectCommand(CliCommandPort):
    """
    List the kinds a person can ask for the IFC elements of: ``infobim context --kind --inspect``.

    A kind (a door, a fire door) is one of the taxonomy of AECO that the ontologies bind to an IFC class whose instances are
    elements. Each is answered with its identifier, which ``infobim project --kind <identifier> --list`` takes, and the names it
    is asked for in each language, its plurals among them. It reads the ontologies, so it needs no project and no model.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="context_kind_inspect",
        logical_component="context",
        description="List the kinds of the taxonomy whose IFC elements can be listed, with the names they are asked for.",
        arguments=[
            {
                "accepts": ["--kind"],
                "description": "Select the kinds of the taxonomy.",
            },
            {
                "accepts": ["--inspect"],
                "description": "List the kinds with their names by language.",
                "usage": "infobim context --kind --inspect",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "context"
    KIND_FLAG: ClassVar[str] = "--kind"
    INSPECT_FLAG: ClassVar[str] = "--inspect"

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """
        Match the listing of the kinds at the CLI routing stage.
        """
        if not args or args[0] != ContextKindInspectCommand.COMPONENT:
            return False

        return sorted(args[1:]) == sorted([ContextKindInspectCommand.KIND_FLAG, ContextKindInspectCommand.INSPECT_FLAG])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        """
        Check if the command is valid.
        Returns True if the command is valid, False otherwise.
        """
        return self.accepts([self.COMPONENT, *self._request.command_args])

    def run(self) -> CommandResponse:
        kinds: List[Dict[str, Any]] = named_kinds()
        return CommandResponse(
            title="Kinds",
            description=f"{len(kinds)} kind(s) whose IFC elements can be listed.",
            content=kinds,
        )
