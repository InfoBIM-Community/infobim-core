from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.domain.model.capability import CapabilityMetadata
from ontobdc.context.plugin.capability.transformation.days_cataloged import DaysCatalogedCapability
from infobim.project.plugin.machine.project_refresh.state import ProjectRefreshProcessState


class ProjectDaysCatalogedCapability(DaysCatalogedCapability):
    """Reuse the cataloging of the days of the dates of the files as a state of the project refresh."""

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "days_cataloged"
        ),
        version="1.0.0",
        name="Days Cataloged",
        description=(
            "Create the day of each date of the timestamps the RO-Crate records for the files of the project, "
            "and relate each file to the day of its date, by reusing the capability of OntoBDC."
        ),
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "refresh", "calendar", "day", "entity", "write"],
        supported_languages=["en", "pt-br"],
        input_schema={"properties": {}},
        output_schema={"properties": {}},
        log_message={
            "info": {"en": "The days of the dates of the files of the project were cataloged."},
            "debug_entry": {"en": "Cataloging the days of the dates of the files of the project."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return ProjectRefreshProcessState.DAYS_CATALOGED.label(lang)

    def description(self, lang: str = "en") -> str:
        return ProjectRefreshProcessState.DAYS_CATALOGED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        result: Dict[str, Any] = super().execute(context)
        result["resulting_state"] = ProjectRefreshProcessState.DAYS_CATALOGED

        return result
