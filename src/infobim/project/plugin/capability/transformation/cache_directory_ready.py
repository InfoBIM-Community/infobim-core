from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.project.domain.model.contract import ProjectContract
from infobim.project.plugin.check.is_cache_directory_ready.check import (
    main as check_cache_directory_ready,
    cache_directory,
)
from infobim.project.plugin.check.is_cache_directory_ready.hotfix import (
    main as create_cache_directory,
)
from infobim.project.plugin.machine.ifc_node_merge.state import IfcNodeMergeProcessState


class CacheDirectoryReadyCapability(TransactionCapability):
    """
    Ensures the reserved InfoBIM dataset has the directory cache, in its root, where what is built from the federation is kept.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "cache_directory_ready"
        ),
        version="1.0.0",
        name="Merged Directory Ready",
        description="The directory of the joined files is in place.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "federate", "merge"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The directory of the joined files is in place."},
            "debug_entry": {"en": "Working."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcNodeMergeProcessState.CACHE_DIRECTORY_READY.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcNodeMergeProcessState.CACHE_DIRECTORY_READY.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        if not project_path.joinpath(ProjectContract.DATASET_NAME).is_dir():
            raise FileNotFoundError(
                f"The project at {project_path} has no {ProjectContract.DATASET_NAME} dataset, "
                f"so it is not an InfoBIM project and has nowhere to keep its cache."
            )
        if check_cache_directory_ready(project_path=str(project_path)) != 0:
            if create_cache_directory(project_path=str(project_path)) != 0:
                raise RuntimeError(f"The directory {cache_directory(project_path)} could not be created.")

        directory: str = str(cache_directory(project_path))
        context.set_parameter_value("cache_directory_path", directory)

        return {"resulting_state": IfcNodeMergeProcessState.CACHE_DIRECTORY_READY, "cache_directory_path": directory}
