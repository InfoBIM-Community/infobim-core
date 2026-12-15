from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.domain.model.capability import CapabilityMetadata
from ontobdc.context.plugin.capability.transformation.days_cataloged import DaysCatalogedCapability
from infobim.project.plugin.machine.project_refresh.state import ProjectRefreshProcessState


class ProjectDaysLinksPrunedCapability(DaysCatalogedCapability):
    """Reuse the pruning of the days as a state of the project refresh."""

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "days_links_pruned"
        ),
        version="1.0.0",
        name="Days Links Pruned",
        description=(
            "Take from each day the related documents that are no longer active in the project: "
            "the files the RO-Crate does not record any more, because they were moved, renamed or deleted, "
            "by reusing the capability of OntoBDC."
        ),
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "refresh", "calendar", "day", "entity", "write"],
        supported_languages=["en", "pt-br"],
        input_schema={"properties": {}},
        output_schema={"properties": {}},
        log_message={
            "info": {"en": "The documents that are no longer active were taken from the days of the project."},
            "debug_entry": {"en": "Taking the documents that are no longer active from the days of the project."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return ProjectRefreshProcessState.DAYS_LINKS_PRUNED.label(lang)

    def description(self, lang: str = "en") -> str:
        return ProjectRefreshProcessState.DAYS_LINKS_PRUNED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        return {
            "resulting_state": ProjectRefreshProcessState.DAYS_LINKS_PRUNED,
            "pruned": self.prune(context),
        }
