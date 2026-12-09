from typing import Dict

from brasidatacenter.tool.adapter import ifc_terms


class IfcTermLabels:
    """
    What the person reads in place of the name of an IFC attribute or property (``OverallHeight``): the names the IFC dictionary
    of buildingSMART gives it, by language, as the fields of the facades name themselves (``labels``). The name of the field stays
    the one of IFC, for it is what a model, a command and an edit call it by.
    """

    #: The languages of the application, by the tag it reads the labels in.
    LANGUAGES = ("en", "pt-br", "es-es")

    @classmethod
    def of_kind(cls, kind: str, code: str) -> Dict[str, str]:
        """The labels of the term of the kind (``property_set``, ``attribute`` or ``property``), one for each language that names it."""
        return {language: named for language in cls.LANGUAGES if (named := ifc_terms.name(kind, code, language))}

    @classmethod
    def attribute(cls, code: str) -> Dict[str, str]:
        """The labels of an attribute of an IFC class: the ones the dictionary gives it as a property, else the ones we give the attribute."""
        return {**cls.of_kind("attribute", code), **cls.of(code)}

    @classmethod
    def property_set(cls, name: str) -> Dict[str, str]:
        """The labels of a property set or quantity set by its name (``Pset_WallCommon``); a set the model defines has none."""
        return cls.of_kind("property_set", name)

    @classmethod
    def of(cls, code: str) -> Dict[str, str]:
        """
        The labels of the attribute or property, one for each language the dictionary names it in. A term the dictionary does not
        have (a property of a set the model defines) has none, and the application shows its name.
        """
        return {language: named for language in cls.LANGUAGES if (named := ifc_terms.name("property", code, language))}
