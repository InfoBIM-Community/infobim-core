from typing import Any, Dict
from pathlib import Path

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.parameter import RequiredParameter
from ontobdc.shared.adapter.capability import TransformationCapability
from ontobdc.shared.domain.model.capability import CapabilityMetadata
from ontobdc.storage.plugin.machine.open_file.port import OpenFileChainSupport

from infobim.drawing.adapter.taxonomy import DrawingViewContextKeys


class ConvertedDxfSavedCapability(TransformationCapability):
    """
    Take the DXF a DWG was already converted into, and point the open-file path at it.

    The conversion happened before the command ran, so nothing is converted
    here and nothing is kept: the open-file path is replaced by the DXF
    received, as the DWG to DXF conversion does, and it is the one the
    command reads.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id="org.infobim.drawing.plugin.capability.transformation.converted_dxf_saved",
        version="1.0.0",
        name="Converted DXF Saved",
        description=(
            "Point the open-file path at the DXF received for a DWG sheet."
        ),
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "drawing", "dwg", "dxf", "transformation"],
        supported_languages=["en"],
        input_schema={
            "properties": {
                DrawingViewContextKeys.DRAWING_SOURCE_PATH: {"type": "string", "required": True},
                DrawingViewContextKeys.CONVERTED_DXF_PATH: {"type": "string", "required": True},
            },
        },
        output_schema={
            "properties": {
                OpenFileChainSupport.PATH_KEY: {"type": "string"},
            },
        },
    )

    def label(self, lang: str = "en") -> str:
        return self.metadata.name

    def description(self, lang: str = "en") -> str:
        return self.metadata.description

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        sheet: Path = Path(
            RequiredParameter.of(context, DrawingViewContextKeys.DRAWING_SOURCE_PATH)
        ).expanduser().resolve()
        received: Path = Path(
            RequiredParameter.of(context, DrawingViewContextKeys.CONVERTED_DXF_PATH)
        ).expanduser().resolve()
        if sheet.suffix.lower() != ".dwg":
            raise ValueError(f"A converted DXF is received for a DWG sheet, not for {sheet}.")
        if not sheet.is_file():
            raise ValueError(f"Source DWG file is missing: {sheet}")
        if received.suffix.lower() != ".dxf" or not received.is_file():
            raise ValueError(f"The converted DXF is not a DXF file: {received}")

        context.set_parameter_value(OpenFileChainSupport.PATH_KEY, str(received))

        return {OpenFileChainSupport.PATH_KEY: str(received)}
