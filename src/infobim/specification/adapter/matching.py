"""Evaluate IDS applicability with IfcOpenShell ifctester."""

from typing import Any, Dict, List, Optional, Sequence, Set

from infobim.specification.adapter.facets import FacetDocument, IFC_VERSIONS
from infobim.specification.adapter.runtime import ifctester_ids


class ApplicabilityMatcher:
    """Which elements an IDS applicability catches, using ifctester."""

    @classmethod
    def match(
        cls,
        model: Any,
        applicability: Dict[str, Any],
        ifc_versions: Sequence[str],
        allowed_ids: Optional[Set[str]] = None,
    ) -> List[Any]:
        """
        The elements of ``model`` that the applicability catches.

        Raises:
            ValueError: the applicability is not a valid IDS applicability.
            RuntimeError: ifctester is not installed.
        """
        versions: List[str] = list(ifc_versions) or list(IFC_VERSIONS)
        xml: str = FacetDocument.ids_xml_for_applicability(applicability, versions)
        ids_module: Any = ifctester_ids()
        try:
            document: Any = ids_module.from_string(xml, validate=True)
        except Exception as error:
            raise ValueError(f"The applicability is not a valid IDS applicability: {error}") from error
        specification: Any = document.specifications[0]
        specification.check_ifc_version(model)
        specification.validate(model)
        matched: List[Any] = []
        for element in specification.applicable_entities:
            global_id: str = str(getattr(element, "GlobalId", "") or "")
            if allowed_ids is not None and global_id not in allowed_ids:
                continue
            matched.append(element)
        return matched
