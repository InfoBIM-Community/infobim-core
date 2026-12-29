from typing import Any, ClassVar, Dict, List, Tuple, Type

from ontobdc.cli.adapter.example import CommandExamples
from ontobdc.cli.adapter.tree import CommandTreeAdapter
from ontobdc.shared.adapter.loader import CommandLoader
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import HelpCommandResponse

from infobim.cli.plugin.command.base import InfoBIMBaseCommand


class ComponentHelpCommand(InfoBIMBaseCommand):
    """
    The help of a component: ``infobim <component>``, ``--help`` and ``-h``.

    It shows how to use the component, the essential examples (the ones its
    ``METADATA`` declares), the tree of its commands and where the complete
    examples are. A component declares its ``METADATA``, title and
    description, and nothing else.
    """

    COMPONENT: ClassVar[str]
    TITLE: ClassVar[str]
    DESCRIPTION: ClassVar[str]
    HELP_FLAGS: ClassVar[Tuple[str, ...]] = ("--help", "-h")

    @classmethod
    def accepts(cls, args: List[str]) -> bool:
        """
        Match the component alone, optionally with a help flag as the only other word.
        """
        if not args or args[0] != cls.COMPONENT:
            return False

        return cls._asks_for_help(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        super().__init__(request)

    def check(self) -> bool:
        return self._asks_for_help(self._request.command_args)

    @classmethod
    def _asks_for_help(cls, scoped_args: List[str]) -> bool:
        return not scoped_args or (len(scoped_args) == 1 and scoped_args[0] in cls.HELP_FLAGS)

    def run(self) -> HelpCommandResponse:
        component_commands: List[Tuple[str, Type[CliCommandPort]]] = [
            (self.COMPONENT, command_class)
            for command_class in CommandLoader(
                self.COMPONENT,
                self._logger,
                root_package=self.ROOT_PACKAGE,
            ).get_all()
        ]
        catalog: List[Dict[str, Any]] = CommandTreeAdapter(
            logger=self._logger,
            root_package=self.ROOT_PACKAGE,
            executable=self.EXECUTABLE,
            command_classes=component_commands,
        ).catalog()

        content: Dict[str, Any] = {
            "Usage": f"{self.EXECUTABLE} {self.COMPONENT} [flags/parameters]",
            "Examples": list(self.METADATA.examples),
            "Commands": catalog,
            "More examples": f"{self.EXECUTABLE} {self.COMPONENT} {ComponentExamplesCommand.EXAMPLES_FLAG}",
        }

        return HelpCommandResponse(
            title=self.TITLE,
            description=self.DESCRIPTION,
            content=content,
        )


class ComponentExamplesCommand(InfoBIMBaseCommand):
    """
    The complete examples of a component: ``infobim <component> --examples``.

    Each one is a flow of several steps, from the start to the answer, that
    does not fit in the help. A component declares its ``METADATA`` and its
    ``FLOWS``, each with what it does and the steps in the order they run.
    """

    EXAMPLES_FLAG: ClassVar[str] = "--examples"

    COMPONENT: ClassVar[str]
    FLOWS: ClassVar[Dict[str, List[Dict[str, str]]]]

    @classmethod
    def accepts(cls, args: List[str]) -> bool:
        """
        Match the component with ``--examples`` as the only other word.
        """
        return args == [cls.COMPONENT, cls.EXAMPLES_FLAG]

    def __init__(self, request: CliCommandRequest) -> None:
        super().__init__(request)

    def check(self) -> bool:
        return self._request.command_args == [self.EXAMPLES_FLAG]

    def run(self) -> HelpCommandResponse:
        return HelpCommandResponse(
            title=f"Examples of infobim {self.COMPONENT}",
            description="Complete flows, ready to be copied. Change the names, the paths and the ids for yours.",
            content={title: CommandExamples.as_shell(steps) for title, steps in self.FLOWS.items()},
        )
