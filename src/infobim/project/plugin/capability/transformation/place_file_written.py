import math
from pathlib import Path
from typing import Any, Dict, Optional

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.domain.model.capability import CapabilityMetadata
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.project.plugin.machine.federation_place_create.state import FederationPlaceCreateProcessState
from infobim.ifc.adapter.federation_place import FederationPlace
from infobim.ifc.adapter.element_index import IfcElementIndex
from infobim.project.plugin.check.is_federated_directory_ready.check import (
    federated_directory,
    main as check_federated_directory_ready,
)
from infobim.ifc.adapter.element_classes import IfcElementClasses
from infobim.ifc.adapter.triple_model import IfcModelFromTriples
from infobim.project.plugin.check.is_federated_directory_ready.hotfix import main as create_federated_directory


class PlaceFileWrittenCapability(TransactionCapability):
    """
    Writes the IFC file of a new site, building or storey in the federation directory.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id="org.infobim.project.plugin.capability.transformation.target.place_file_written",
        version="1.0.0",
        name="Place File Written",
        description="Writes the IFC file of a new site, building or storey in the federation directory.",
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "project", "federation"],
        supported_languages=["en", "pt-br"],
        log_message={"info": {"en": "The IFC file of the place is written."}, "debug_entry": {"en": "Writes the IFC file of a new site, building or storey in the federation directory."}},
    )

    def label(self, lang: str = "en") -> str:
        return "Place File Written"

    def description(self, lang: str = "en") -> str:
        return "Writes the IFC file of a new site, building or storey in the federation directory."

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        project_path: Path = Path(RequiredParameter.of(context, "container_path")).expanduser().resolve()
        ifc_class: str = RequiredParameter.of(context, "ifc_class")
        name: str = RequiredParameter.of(context, "element_name")
        height: Optional[str] = context.get_parameter_value("element_elevation")
        if ifc_class not in FederationPlace.CLASSES:
            raise ValueError(f"{ifc_class} is not a place; a place is one of {', '.join(FederationPlace.CLASSES)}.")
        parent: Optional[str] = context.get_parameter_value("place_parent")
        parent_class: Optional[str] = FederationPlace.PARENTS.get(ifc_class)
        if parent_class is None and parent is not None:
            raise ValueError(f"An {ifc_class} is in no other place, and takes no --parent.")
        if parent_class is not None and parent is None:
            raise ValueError(f"An {ifc_class} needs its --parent: the GlobalId of the {parent_class} it is in.")
        if ifc_class == FederationPlace.STOREY_CLASS and height is None:
            raise ValueError(f"An {FederationPlace.STOREY_CLASS} needs its --elevation, in metres.")
        if ifc_class != FederationPlace.STOREY_CLASS and height is not None:
            raise ValueError(f"Only an {FederationPlace.STOREY_CLASS} takes --elevation, and the class is {ifc_class}.")
        elevation: Optional[float] = None if height is None else float(height)
        if elevation is not None and not math.isfinite(elevation):
            raise ValueError(f"The elevation has to be a number of metres: {height}.")

        levels: Dict[str, Any] = (
            {level: None for level in IfcElementIndex.LEVELS} if parent is None else FederationPlace.levels_under(project_path, parent, parent_class)
        )

        import ifcopenshell.guid
        import ifcopenshell.util.unit

        schema: str = IfcElementClasses.schema_of(project_path)
        model: Any = IfcModelFromTriples().create(project_path, schema)
        guid: str = ifcopenshell.guid.new()
        place: Any = model.create_entity(ifc_class, GlobalId=guid, Name=name)
        model.create_entity("IfcRelAggregates", GlobalId=ifcopenshell.guid.new(), RelatingObject=model.by_type("IfcProject")[0], RelatedObjects=[place])
        if elevation is not None:
            if ifcopenshell.util.unit.get_project_unit(model, "LENGTHUNIT") is None:
                raise ValueError("The project declares no length unit, so the storey cannot be placed at a height: set the length unit of the IfcProject first.")
            origin: Any = model.createIfcCartesianPoint((0.0, 0.0, elevation / ifcopenshell.util.unit.calculate_unit_scale(model)))
            place.ObjectPlacement = model.createIfcLocalPlacement(None, model.createIfcAxis2Placement3D(origin))

        directory: Path = federated_directory(project_path)
        if check_federated_directory_ready(project_path=str(project_path)) != 0 and create_federated_directory(project_path=str(project_path)) != 0:
            raise RuntimeError(f"The federation directory {directory} of {project_path.name} is not there and could not be made.")
        target: Path = directory / f"{guid}.ifc"
        model.write(str(target))
        context.set_parameter_value("place_guid", guid)
        context.set_parameter_value("place_file", target.resolve().relative_to(project_path).as_posix())
        context.set_parameter_value("place_elevation", elevation)
        context.set_parameter_value("place_levels", levels)

        return {"resulting_state": FederationPlaceCreateProcessState.PLACE_FILE_WRITTEN}
