from typing import ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentExamplesCommand


class RunExamplesCommand(ComponentExamplesCommand):
    """
    Complete examples of ``infobim run``: ``infobim run --examples``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="infobim_run_examples",
        logical_component="run",
        description="Show complete examples, step by step.",
        depends_on=None,
        arguments=[
            {
                "accepts": ["--examples"],
                "description": "Show flows of several steps, ready to be copied.",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "run"

    FLOWS: ClassVar[Dict[str, List[Dict[str, str]]]] = {
        "Run a state machine on a project": [
            {
                "description": "List the projects, with the id of each one",
                "command": "infobim project --list",
            },
            {
                "description": "Run the machine on one of them",
                "command": "infobim run --global-id PROJECT_ID --fsm machine.yaml",
            },
        ],
    }
