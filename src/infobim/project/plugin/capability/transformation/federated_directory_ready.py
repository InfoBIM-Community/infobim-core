from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.project.domain.model.contract import ProjectContract
from infobim.project.plugin.check.is_federated_directory_ready.check import (
    federated_directory,
    main as check_federated_directory_ready,
)
from infobim.project.plugin.check.is_federated_directory_ready.hotfix import (
    main as create_federated_directory,
)
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class FederatedDirectoryReadyCapability(TransactionCapability):
    """
    Puts in place the directory the federation keeps what it produces in.

    The directory is ``payload/federated`` of the reserved InfoBIM dataset.
    It is checked first and created only when it is missing. The reserved
    dataset itself is not created here: a project without it is not an
    InfoBIM project, and the error says so.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "federated_directory_ready"
        ),
        version="1.0.0",
        name="Federated Directory Ready",
        description="Ensure the reserved InfoBIM dataset has the directory payload/federated.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "element", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The directory of the federation is in place."},
            "debug_entry": {"en": "Looking for the directory of the federation."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.FEDERATED_DIRECTORY_READY.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.FEDERATED_DIRECTORY_READY.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        dataset_path: Path = project_path / ProjectContract.DATASET_NAME
        if not dataset_path.is_dir():
            raise FileNotFoundError(
                f"The project at {project_path} has no {ProjectContract.DATASET_NAME} dataset, "
                f"so it is not an InfoBIM project and has nowhere to keep its federation."
            )

        if check_federated_directory_ready(project_path=str(project_path)) != 0:
            if create_federated_directory(project_path=str(project_path)) != 0:
                raise RuntimeError(
                    f"The directory {federated_directory(project_path)} could not be created."
                )

        directory: str = str(federated_directory(project_path))
        context.set_parameter_value("federated_directory_path", directory)

        return {
            "resulting_state": IfcElementFederateProcessState.FEDERATED_DIRECTORY_READY,
            "federated_directory_path": directory,
        }
