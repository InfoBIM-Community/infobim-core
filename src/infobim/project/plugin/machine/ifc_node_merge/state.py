from typing import Any, Dict

from infobim.project.plugin.machine.ifc_node_merge.port import IfcNodeMergeProcessStatePort


class IfcNodeMergeProcessState(IfcNodeMergeProcessStatePort):
    """
    The states the joining of the federated elements of a scope passes through (the scope is the elements under a node, a site, a
    building, a storey or a space, or the ones the node is the last place of, or the ones in no place, of one IFC class or of all):
    the directory the joined files are cached in is put in place, then the elements of the scope are found in the index of the
    federation, then the join is signed (the hashes of the files of the elements, with the version of the joining, make the name of
    the cached file), then, when no cached file has that name, their files are joined in a new IFC file, and last that file is
    validated and, being valid, takes its name in the cache. IFC_MERGED_VALIDATED is, and always has to be, the last state of the
    machine: every state that is added goes before it.
    """

    UNDEFINED = "__undefined__"
    CACHE_DIRECTORY_READY = "__cache_directory_ready__"
    FEDERATED_NODE_FOUND = "__federated_node_found__"
    IFC_MERGE_SIGNED = "__ifc_merge_signed__"
    IFC_FEDERATED_MERGED = "__ifc_federated_merged__"
    IFC_MERGED_VALIDATED = "__ifc_merged_validated__"

    def __init__(self, _: str) -> None:
        self._labels: Dict[str, str] = {}
        self._descriptions: Dict[str, str] = {}

    def bind_presentation_metadata(
        self,
        label: Any = None,
        description: Any = None,
    ) -> None:
        self._labels = self._normalize_presentation_metadata(label)
        self._descriptions = self._normalize_presentation_metadata(description)

    def label(self, lang: str = "en") -> str:
        return self._localized_presentation_metadata(
            values=self._labels,
            lang=lang,
            default=self.value,
        )

    def description(self, lang: str = "en") -> str:
        return self._localized_presentation_metadata(
            values=self._descriptions,
            lang=lang,
            default="",
        )

    @staticmethod
    def get_state(state: str) -> "IfcNodeMergeProcessState":
        return getattr(IfcNodeMergeProcessState, state.upper())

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
    def _localized_presentation_metadata(
        values: Dict[str, str],
        lang: str,
        default: str,
    ) -> str:
        normalized_lang: str = lang.strip().lower().replace("_", "-")
        return values.get(normalized_lang, values.get("en", default))
