from typing import List, Type

from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.container.plugin.command.dataset_attach import (
    ContainerAttachDatasetCommand,
)

from infobim.project.adapter.proxy import ContainerCommandProxy


class ProjectAttachDatasetCommand(ContainerCommandProxy):
    """
    Attaches a dataset a project holds and does not register: ``infobim project --attach-dataset <folder>``.

    It is what ``ontobdc container --attach-dataset`` does for the container of the project: the folder, which
    carries the metadata of a dataset (often one copied from another container), becomes a dataset of the project and
    the project's container is refreshed.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_attach_dataset",
        logical_component="project",
        description="Attach a dataset an InfoBIM Project holds and does not register.",
        arguments=[
            {
                "accepts": ["--global-id"],
                "valued": True,
                "parameter": "global_id",
                "description": (
                    "Select the project that holds the dataset, by the GlobalId carried by its IfcProject or by the "
                    "container storage identifier. When omitted, the project is resolved from the current working "
                    "directory."
                ),
                "type": "str",
            },
            {
                "accepts": ["--attach-dataset"],
                "valued": True,
                "description": "The folder of the project that carries the metadata of the dataset to register.",
                "type": "str",
            },
        ],
    )

    TARGET = ContainerAttachDatasetCommand

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """
        Match the dataset attach at the CLI routing stage.
        """
        target: Type[CliCommandPort] = ProjectAttachDatasetCommand.TARGET

        return ContainerCommandProxy.accepts_as_target(target, args)
