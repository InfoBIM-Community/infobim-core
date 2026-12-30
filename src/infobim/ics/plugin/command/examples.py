from typing import ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentExamplesCommand


class IcsExamplesCommand(ComponentExamplesCommand):
    """Complete examples of ``infobim ics``."""

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="ics_examples",
        logical_component="ics",
        description="Show complete examples, step by step.",
        depends_on=None,
        arguments=[
            {"accepts": ["--examples"], "description": "Show flows of several steps, ready to be copied."},
        ],
    )

    COMPONENT: ClassVar[str] = "ics"

    FLOWS: ClassVar[Dict[str, List[Dict[str, str]]]] = {
        "Author and apply a color specification": [
            {"description": "Work from the folder of the project", "command": "cd my-project"},
            {
                "description": "Propose applicability from one element",
                "command": "infobim ics --from-element --guid ELEMENT_GUID",
            },
            {
                "description": "Write the ICS file from the editor document",
                "command": "infobim ics --create cores-por-fase.icsx --document DOCUMENT_JSON",
            },
            {"description": "Validate the file", "command": "infobim ics --validate cores-por-fase.icsx"},
            {
                "description": "Evaluate it against one model",
                "command": "infobim ics --evaluate cores-por-fase.icsx --ifc-model-path model.ifc",
            },
        ],
    }
