from typing import ClassVar


class ProjectContract:
    """
    What an OntoBDC container must carry to be an InfoBIM project.

    A project is a container plus one reserved dataset, and that dataset
    holds the IfcProject the whole model hangs from. The names below are the
    contract: change one and an existing project stops being recognised.
    """

    DATASET_NAME: ClassVar[str] = ".__infobim__"
    DATASET_TITLE: ClassVar[str] = "InfoBIM Project"
    PAYLOAD_DIRECTORY_NAME: ClassVar[str] = "payload"
    TRIPLE_DIRECTORY_NAME: ClassVar[str] = "triple"
    LINKSET_DIRECTORY_NAME: ClassVar[str] = "linkset"
    FEDERATED_DIRECTORY_NAME: ClassVar[str] = "federated"
    CACHE_DIRECTORY_NAME: ClassVar[str] = "cache"
    IFC_PROJECT_FILE_NAME: ClassVar[str] = "ifc_project.ttl"
    FEDERATED_STOREYS_FILE_NAME: ClassVar[str] = "federated_storeys.ttl"
    FEDERATED_ELEMENTS_FILE_NAME: ClassVar[str] = "federated_elements.ttl"
    FEDERATED_SPREADSHEETS_FILE_NAME: ClassVar[str] = "federated_spreadsheets.ttl"
    SHEET_TEMPLATES_FILE_NAME: ClassVar[str] = "sheet_templates.ttl"
    FEDERATED_SHEETS_FILE_NAME: ClassVar[str] = "federated_sheets.ttl"

    REPORT_DATASET_NAME: ClassVar[str] = ".__report__"
    REPORT_DATASET_TITLE: ClassVar[str] = "InfoBIM Report"
    DOCUMENT_DIRECTORY_NAME: ClassVar[str] = "document"

    INFOBIM_NAMESPACE: ClassVar[str] = "https://infobim.org/ontology/ns#"

    # Schema dispatch uses the official buildingSMART release URI directly.
    # No parallel short schema identifier is part of the project contract.
    IFC_SCHEMA_URI_BASE: ClassVar[str] = (
        "https://standards.buildingsmart.org/IFC/RELEASE/"
    )
    DEFAULT_IFC_SCHEMA: ClassVar[str] = (
        "https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/"
    )

    # IFC RDF terms remain in the buildingSMART ifcOWL namespace. The schema
    # check resolves that vocabulary namespace to the official RELEASE URI
    # used for loader dispatch.
    IFCOWL_NAMESPACE_BASE: ClassVar[str] = (
        "https://standards.buildingsmart.org/IFC/DEV/"
    )
    IFCOWL_NAMESPACE: ClassVar[str] = (
        "https://standards.buildingsmart.org/IFC/DEV/IFC4_3/OWL#"
    )

    IFC_PROJECT_CLASS: ClassVar[str] = f"{IFCOWL_NAMESPACE}IfcProject"
    IFC_PROJECT_GLOBAL_ID_PROPERTY: ClassVar[str] = (
        f"{IFCOWL_NAMESPACE}globalId_IfcRoot"
    )
    IFC_PROJECT_NAME_PROPERTY: ClassVar[str] = f"{IFCOWL_NAMESPACE}name_IfcRoot"
