from typing import ClassVar

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentHelpCommand


class RunBaseCommand(ComponentHelpCommand):
    """
    Entry-point command shown when running ``infobim run``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="infobim_run_base",
        logical_component="run",
        description="Base run component command handler.",
        depends_on=None,
        arguments=[
            {
                "accepts": [
                    "--help",
                    "-h",
                ],
                "description": (
                    "Print the essential examples and the tree of commands "
                    "registered under the ``run`` component of InfoBIM."
                ),
            },
        ],
        examples=[
            {
                "description": "Run a state machine on the project of the current folder",
                "command": "infobim run --fsm machine.yaml",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "run"
    TITLE: ClassVar[str] = "Run Commands"
    DESCRIPTION: ClassVar[str] = "Available utilities to run state machines on a project."
