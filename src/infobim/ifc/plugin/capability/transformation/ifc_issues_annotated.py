from pathlib import Path
from typing import Any, Dict, List
from uuid import NAMESPACE_URL, uuid5

from ontobdc.annotate.domain.model.annotate import Annotation
from ontobdc.annotate.plugin.capability.transformation.annotation_type_identified import (
    AnnotationTypeIdentifiedCapability,
)
from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.container.adapter.document_iri import ContainerDocumentIri
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.annotate.adapter.csv_repository import AnnotationCsvRepository


class IfcIssuesAnnotatedCapability(TransactionCapability):
    """
    Annotates, as an issue of the project, each verification of the health of the model that did not hold.

    The annotation is titled by the verification and the model, tells why in its text and refers to the model. Its id comes from
    the model and the verification, so checking the model again replaces its issue instead of adding another. A model that is
    healthy annotates nothing. It is not a state of the health check machine for now: the machine ends at the validation.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id="org.infobim.ifc.plugin.capability.transformation.target.ifc_issues_annotated",
        version="1.0.0",
        name="IFC Issues Annotated",
        description="Annotate as issues the verifications of the health of the IFC model that did not hold.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "ifc", "health", "annotation"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The issues were annotated."},
            "debug_entry": {"en": "Annotating the issues."},
        },
    )

    ISSUE_TYPE: str = "issue"

    def label(self, lang: str = "en") -> str:
        return "IFC Issues Annotated"

    def description(self, lang: str = "en") -> str:
        return "Each verification that did not hold was annotated as an issue of the project."

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        model_path: Path = Path(str(RequiredParameter.of(context, "ifc_model_file_path")))
        scope: str = str(RequiredParameter.of(context, "ifc_model_scope"))
        kept: Any = context.get_parameter_value("ifc_health_results")
        if not isinstance(kept, list):
            raise ValueError("The states that check the IFC model did not say what they found.")
        failed: List[Dict[str, Any]] = [result for result in kept if not result["passed"]]

        annotated: List[str] = []
        if failed:
            context.set_parameter_value(AnnotationTypeIdentifiedCapability.ANNOTATION_TYPE_KEY, self.ISSUE_TYPE)
            issue_type: str = AnnotationTypeIdentifiedCapability.identifier_of(
                AnnotationTypeIdentifiedCapability.annotation_type_iri(context)
            )
            document: str = str(ContainerDocumentIri.of(project_path, model_path))
            annotations: List[Annotation] = [
                Annotation(
                    global_id=str(uuid5(NAMESPACE_URL, f"infobim:health:{scope}:{result['identifier']}")),
                    annotation_type=issue_type,
                    title=f"{result['label']}: {scope}",
                    text="\n\n".join(result["details"]),
                    related_documents=[document],
                )
                for result in failed
            ]
            context.set_parameter_value("entity_repository", AnnotationCsvRepository())
            try:
                Annotation.save_all(annotations, context, str(project_path))
            finally:
                context.delete_parameter("entity_repository")
            annotated = [annotation.global_id for annotation in annotations]

        return {
            "ifc_issues_annotated": annotated,
        }
