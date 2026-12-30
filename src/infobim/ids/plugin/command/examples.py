from typing import ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentExamplesCommand


class IdsExamplesCommand(ComponentExamplesCommand):
    """Complete examples of ``infobim ids``."""

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="ids_examples",
        logical_component="ids",
        description="Show complete examples, step by step.",
        depends_on=None,
        arguments=[
            {"accepts": ["--examples"], "description": "Show flows of several steps, ready to be copied."},
        ],
    )

    COMPONENT: ClassVar[str] = "ids"

    FLOWS: ClassVar[Dict[str, List[Dict[str, str]]]] = {
        "Author and check an IDS": [
            {"description": "Work from the folder of the project", "command": "cd my-project"},
            {
                "description": "Propose applicability and requirements from one element",
                "command": "infobim ids --from-element --guid ELEMENT_GUID",
            },
            {
                "description": "Write the IDS file from the editor document",
                "command": "infobim ids --create walls-need-phase.ids --document DOCUMENT_JSON",
            },
            {"description": "Validate the file", "command": "infobim ids --validate walls-need-phase.ids"},
            {
                "description": "Evaluate it against one model",
                "command": "infobim ids --evaluate walls-need-phase.ids --ifc-model-path model.ifc",
            },
        ],
    }
