from typing import Any, Dict

from infobim.ifc.plugin.machine.ifc_model_health.port import IfcModelHealthProcessStatePort


class IfcModelHealthProcessState(IfcModelHealthProcessStatePort):
    """
    The states the health check of an IFC model passes through: the model is found, then each verification of its geometric
    health is run, one in each state, and last the model is validated against the schema it declares and the EXPRESS rules of it,
    and the report of all of that is written to the report dataset of the project. A verification that does not hold does not stop
    the machine: it is what the machine reports. IFC_MODEL_VALIDATED is, and always has to be, the last state of the machine:
    every state that is added goes before it.
    """

    UNDEFINED = "__undefined__"
    IFC_MODEL_FOUND = "__ifc_model_found__"
    IFC_MODEL_DECLARATION_CHECKED = "__ifc_model_declaration_checked__"
    IFC_PROJECT_SYNC_CHECKED = "__ifc_project_sync_checked__"
    UNITS_CHECKED = "__units_checked__"
    GEOMETRIC_REPRESENTATION_CONTEXT_CHECKED = "__geometric_representation_context_checked__"
    SHAPE_REPRESENTATION_CONTEXT_CHECKED = "__shape_representation_context_checked__"
    SPATIAL_STRUCTURE_CHECKED = "__spatial_structure_checked__"
    OBJECT_PLACEMENT_CHECKED = "__object_placement_checked__"
    IFC_MODEL_VALIDATED = "__ifc_model_validated__"

    def __init__(self, _: str) -> None:
        self._labels: Dict[str, str] = {}
        self._descriptions: Dict[str, str] = {}

    def bind_presentation_metadata(self, label: Any = None, description: Any = None) -> None:
        self._labels = self._normalize_presentation_metadata(label)
        self._descriptions = self._normalize_presentation_metadata(description)

    def label(self, lang: str = "en") -> str:
        return self._localized_presentation_metadata(values=self._labels, lang=lang, default=self.value)

    def description(self, lang: str = "en") -> str:
        return self._localized_presentation_metadata(values=self._descriptions, lang=lang, default="")

    @staticmethod
    def get_state(state: str) -> "IfcModelHealthProcessState":
        return getattr(IfcModelHealthProcessState, state.upper())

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
