from typing import Any, Dict

from ontobdc.container.plugin.machine.file_move.port import FileMoveProcessStatePort


class ProjectFileMoveProcessState(FileMoveProcessStatePort):
    """
    The states the move of a file or folder of a project passes through: those of the container's, then the ones that
    are the project's, which keep what the project says of the files by their path.
    """

    UNDEFINED = "__undefined__"
    MOVE_VALIDATED = "__move_validated__"
    FILE_MOVED = "__file_moved__"
    FILE_HISTORY_RELOCATED = "__file_history_relocated__"
    DOCUMENT_REFERENCES_REPOINTED = "__document_references_repointed__"
    IFC_ORIGINALS_REPOINTED = "__ifc_originals_repointed__"
    ELEMENT_DRAWINGS_REPOINTED = "__element_drawings_repointed__"
    SPREADSHEETS_REPOINTED = "__spreadsheets_repointed__"
    MOVED_PROJECT_REFRESHED = "__moved_project_refreshed__"

    def __init__(self, _: str) -> None:
        self._labels: Dict[str, str] = {}
        self._descriptions: Dict[str, str] = {}

    def bind_presentation_metadata(self, label: Any = None, description: Any = None) -> None:
        self._labels = self._normalize_presentation_metadata(label)
        self._descriptions = self._normalize_presentation_metadata(description)

    def label(self, lang: str = "en") -> str:
        return self._localized_presentation_metadata(self._labels, lang, self.value)

    def description(self, lang: str = "en") -> str:
        return self._localized_presentation_metadata(self._descriptions, lang, "")

    @staticmethod
    def get_state(state: str) -> "ProjectFileMoveProcessState":
        return getattr(ProjectFileMoveProcessState, state.upper())

    @staticmethod
    def _normalize_presentation_metadata(value: Any) -> Dict[str, str]:
        if isinstance(value, str):
            return {"en": value}
        if not isinstance(value, dict):
            return {}

        return {
            str(language).strip().lower().replace("_", "-"): str(text)
            for language, text in value.items()
            if str(language).strip() and text is not None
        }

    @staticmethod
    def _localized_presentation_metadata(values: Dict[str, str], lang: str, default: str) -> str:
        normalized_lang: str = lang.strip().lower().replace("_", "-")
        return values.get(normalized_lang, values.get("en", default))
