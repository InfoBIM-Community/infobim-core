"""Import the engines that read IFC and evaluate IDS facets."""

from typing import Any


def ifcopenshell() -> Any:
    """
    The ifcopenshell module.

    Raises:
        RuntimeError: ifcopenshell is not installed.
        ImportError: ifcopenshell is installed but cannot be imported.
    """
    try:
        import ifcopenshell as module
    except ModuleNotFoundError as error:
        if error.name != "ifcopenshell":
            raise
        raise RuntimeError("Reading IFC models needs ifcopenshell, which is not installed here.") from error
    return module


def ifctester_ids() -> Any:
    """
    The ifctester.ids module.

    Raises:
        RuntimeError: ifctester is not installed.
        ImportError: ifctester is installed but cannot be imported.
    """
    try:
        import ifctester.ids as module
    except ModuleNotFoundError as error:
        if error.name not in {"ifctester", "ifctester.ids"}:
            raise
        raise RuntimeError(
            "Evaluating IDS applicability needs ifctester, which is not installed here."
        ) from error
    return module


def ifc_element_util() -> Any:
    """The ifcopenshell.util.element module."""
    ifcopenshell()
    import ifcopenshell.util.element as module

    return module


def ifc_classification_util() -> Any:
    """The ifcopenshell.util.classification module."""
    ifcopenshell()
    import ifcopenshell.util.classification as module

    return module


def xmlschema() -> Any:
    """
    The xmlschema module.

    Raises:
        RuntimeError: xmlschema is not installed.
        ImportError: xmlschema is installed but cannot be imported.
    """
    try:
        import xmlschema as module
    except ModuleNotFoundError as error:
        if error.name != "xmlschema":
            raise
        raise RuntimeError("Validating an ICS file needs xmlschema, which is not installed here.") from error
    return module
