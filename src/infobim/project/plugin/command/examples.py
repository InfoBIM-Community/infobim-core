from typing import ClassVar, Dict, List

from ontobdc.cli.domain.model.command import CliCommandMetadata

from infobim.cli.adapter.component import ComponentExamplesCommand


class ProjectExamplesCommand(ComponentExamplesCommand):
    """
    Complete examples of ``infobim project``: ``infobim project --examples``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_examples",
        logical_component="project",
        description="Show complete examples, step by step.",
        depends_on=None,
        arguments=[
            {
                "accepts": ["--examples"],
                "description": "Show flows of several steps, ready to be copied.",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"

    FLOWS: ClassVar[Dict[str, List[Dict[str, str]]]] = {
        "Start a workspace and create a project": [
            {
                "description": "Go to the folder of the projects",
                "command": "cd /path/to/projects",
            },
            {
                "description": "Prepare the folder, once",
                "command": "infobim init",
            },
            {
                "description": "Create the project; the answer has its id",
                "command": 'infobim project --create "My project"',
            },
            {
                "description": "List the projects of the folder",
                "command": "infobim project --list",
            },
            {
                "description": "Inspect the project by its id",
                "command": "infobim project --global-id PROJECT_ID --inspect",
            },
        ],
        "Add an IFC model to a project": [
            {
                "description": "Copy the model into the folder of the project",
                "command": "cp /path/to/model.ifc my-project/",
            },
            {
                "description": "Work from the folder of the project",
                "command": "cd my-project",
            },
            {
                "description": "Bring the project up to date with its files",
                "command": "infobim project --refresh",
            },
            {
                "description": "See the model in the project",
                "command": "infobim project --inspect",
            },
            {
                "description": "Check the project",
                "command": "infobim project --health",
            },
            {
                "description": "List the elements of the model",
                "command": "infobim project --entity IfcElement --list",
            },
        ],
        "Use a project copied from another machine": [
            {
                "description": "Find the projects under a folder",
                "command": "infobim project --scan --root /path/to/folder",
            },
            {
                "description": "Go to the folder of the projects",
                "command": "cd /path/to/folder",
            },
            {
                "description": "Register the copied project",
                "command": "infobim project --attach --project-path my-project",
            },
            {
                "description": "See it in the list",
                "command": "infobim project --list",
            },
        ],
    }
