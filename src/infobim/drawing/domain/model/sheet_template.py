from typing import ClassVar, Dict, Tuple


class SheetTemplateContract:
    """Names of the sheet-template entity, its files and the paper sizes it accepts."""

    ENTITY_IRI: ClassVar[str] = "https://infobim.org/ontology/ns#SheetTemplate"
    ENTITY_NAME: ClassVar[str] = "SheetTemplate"
    ONTOLOGY_FILE_NAME: ClassVar[str] = "sheet_template.ttl"
    TRIPLE_FILE_NAME: ClassVar[str] = "sheet_template.ttl"
    INDEX_FILE_NAME: ClassVar[str] = "sheet_templates.ttl"
    FIXTURE_FILE_NAME: ClassVar[str] = "a3_sheet_template.dxf"
    SUBJECT_BASE: ClassVar[str] = "urn:infobim:sheettemplate/"
    PAPER_SIZES: ClassVar[Dict[str, Tuple[float, float]]] = {
        "A0": (841.0, 1189.0),
        "A1": (594.0, 841.0),
        "A2": (420.0, 594.0),
        "A3": (297.0, 420.0),
        "A4": (210.0, 297.0),
    }


class DrawingSheetContract:
    """Names of a sheet written in the federation, and of the property sets it carries."""

    INDEX_FILE_NAME: ClassVar[str] = "federated_sheets.ttl"
    INDEX_CLASS: ClassVar[str] = "FederatedSheet"
    SUBJECT_BASE: ClassVar[str] = "urn:infobim:federatedsheet/"
    ANNOTATION_CLASS: ClassVar[str] = "IfcAnnotation"
    SHEET_PSET: ClassVar[str] = "EPset_Sheet"
    TITLE_BLOCK_PSET: ClassVar[str] = "EPset_TitleBlock"
    VIEW_PLACEMENT_PSET: ClassVar[str] = "EPset_SheetViews"
    GENERATED_DIRECTORY: ClassVar[str] = "sheets"
