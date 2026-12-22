from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.ifc.adapter.element_phase import IfcElementPhase
from infobim.project.plugin.machine.project_refresh.state import ProjectRefreshProcessState


class ProjectFederatedPhasesIndexedCapability(TransactionCapability):
    """
    Says, in the index of the federation, the phase of each federated element as the files of the federation say it (the ``Status`` of its common property set, see
    ``IfcElementPhase``). The phase is indexed when an element is federated, so this brings to the index the elements that were federated before it had phases.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "federated_phases_indexed"
        ),
        version="1.0.0",
        name="Federated Phases Indexed",
        description="Index the phase of each federated element, as the files of the federation say it.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "refresh", "ifc", "index", "phase"],
        supported_languages=["en", "pt-br"],
        input_schema={"properties": {}},
        output_schema={"properties": {}},
        log_message={
            "info": {"en": "The phases of the federated elements were indexed."},
            "debug_entry": {"en": "Indexing the phases of the federated elements."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return ProjectRefreshProcessState.FEDERATED_PHASES_INDEXED.label(lang)

    def description(self, lang: str = "en") -> str:
        return ProjectRefreshProcessState.FEDERATED_PHASES_INDEXED.description(lang)

    @staticmethod
    def is_indexed(context: CliContextPort) -> bool:
        """Whether the index has the phase of every federated element as the files say it: what executing it would leave, so it would change nothing. It only reads."""
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()

        return not IfcElementPhase.outdated(project_path)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()

        return {
            "resulting_state": ProjectRefreshProcessState.FEDERATED_PHASES_INDEXED,
            "phases_indexed": IfcElementPhase.reindex(project_path),
        }
