from typing import ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentExamplesCommand


class IfcExamplesCommand(ComponentExamplesCommand):
    """
    Complete examples of ``infobim ifc``: ``infobim ifc --examples``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="ifc_examples",
        logical_component="ifc",
        description="Show complete examples, step by step.",
        depends_on=None,
        arguments=[
            {
                "accepts": ["--examples"],
                "description": "Show flows of several steps, ready to be copied.",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "ifc"

    FLOWS: ClassVar[Dict[str, List[Dict[str, str]]]] = {
        "Check a model and read an element": [
            {
                "description": "Work from the folder of the project",
                "command": "cd my-project",
            },
            {
                "description": "Check one model of the project",
                "command": "infobim ifc --health --ifc-model-path model.ifc",
            },
            {
                "description": "List the elements, with their GlobalIds",
                "command": "infobim project --entity IfcElement --list",
            },
            {
                "description": "Inspect one of them",
                "command": "infobim ifc --guid ELEMENT_GUID --inspect",
            },
            {
                "description": "List its property sets",
                "command": "infobim ifc --guid ELEMENT_GUID --pset",
            },
        ],
        "Change an element": [
            {
                "description": "Change its name",
                "command": 'infobim ifc --guid ELEMENT_GUID --update "name=Wall 01"',
            },
            {
                "description": "See the change",
                "command": "infobim ifc --guid ELEMENT_GUID --inspect",
            },
        ],
    }
