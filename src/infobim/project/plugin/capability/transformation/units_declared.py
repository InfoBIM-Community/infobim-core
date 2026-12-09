from pathlib import Path
from typing import Any, Dict, List

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.domain.model.capability import CapabilityMetadata

from infobim.project.adapter.units import ProjectUnits
from infobim.project.plugin.check.is_project_units_declared.check import (
    main as check_project_units_declared,
)
from infobim.project.plugin.check.is_project_units_declared.hotfix import (
    main as declare_project_units,
)
from infobim.project.plugin.machine.ifc_element_federate.state import IfcElementFederateProcessState


class UnitsDeclaredCapability(TransactionCapability):
    """
    Makes the project declare every unit the IFC model of the element declares.

    The units are the ones of the IfcProject of the project, in
    ``payload/triple/ifc_project.ttl`` of the reserved dataset. The units the
    project has are authoritative and are left as they are; the types of unit
    it has none of are copied from the IFC model, with everything each unit holds.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.project.plugin.capability.transformation.target."
            "units_declared"
        ),
        version="1.0.0",
        name="Units Declared",
        description="Ensure the IfcProject of the project declares a unit of every type the IFC model declares.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "ifc", "unit", "federate"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {"en": "The project declares the units of the IFC model."},
            "debug_entry": {"en": "Looking for the units the project does not declare."},
        },
    )

    def label(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.UNITS_DECLARED.label(lang)

    def description(self, lang: str = "en") -> str:
        return IfcElementFederateProcessState.UNITS_DECLARED.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: str = str(Path(RequiredParameter.of(context, "container_path")).expanduser().resolve())
        model_path: str = str(RequiredParameter.of(context, "ifc_element_model_path"))

        copied: List[str] = []
        if check_project_units_declared(project_path=project_path, ifc_model_path=model_path) != 0:
            copied = [key[1] for key in ProjectUnits.missing(Path(project_path), Path(model_path))]
            if declare_project_units(project_path=project_path, ifc_model_path=model_path) != 0:
                raise RuntimeError(
                    f"The project at {project_path} could not be made to declare the units of the model {model_path}."
                )

        context.set_parameter_value("project_units_copied", copied)

        return {
            "resulting_state": IfcElementFederateProcessState.UNITS_DECLARED,
            "project_units_copied": copied,
        }
