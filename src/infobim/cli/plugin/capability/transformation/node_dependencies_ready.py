from pathlib import Path
from typing import Any, Dict

from ontobdc.cli.adapter.repair import CheckedRepair
from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.capability import TransactionCapability
from ontobdc.shared.domain.model.capability import CapabilityMetadata
from ontobdc.storage.adapter.bootstrap import StorageBootstrap

from infobim.cli.plugin.check.is_node_dependencies_ready.check import (
    main as check_node_dependencies_ready,
)
from infobim.cli.plugin.check.is_node_dependencies_ready.hotfix import (
    main as hotfix_node_dependencies_ready,
)
from infobim.cli.plugin.machine.init.state import InfoBIMInitProcessState


class NodeDependenciesReadyCapability(TransactionCapability):
    """
    Installs the npm packages the Node scripts of InfoBIM need.
    """

    METADATA: CapabilityMetadata = CapabilityMetadata(
        id=(
            "org.infobim.cli.plugin.capability.transformation.target."
            "node_dependencies_ready"
        ),
        version="1.0.0",
        name="Node Dependencies Ready",
        description=(
            "Ensure the npm packages of InfoBIM's Node scripts, which "
            "convert DWG sheets into DXF, are installed."
        ),
        author=["http://kb.elias.eng.br/nid/elias.ttl#Elias"],
        tags=["infobim", "init", "node", "npm", "dwg"],
        supported_languages=["en", "pt-br"],
        log_message={
            "info": {
                "en": "The npm packages of the InfoBIM Node scripts are installed.",
            },
            "debug_entry": {
                "en": "Installing the npm packages of the InfoBIM Node scripts.",
            },
        },
    )

    def label(self, lang: str = "en") -> str:
        return InfoBIMInitProcessState.NODE_DEPENDENCIES_READY.label(lang)

    def description(self, lang: str = "en") -> str:
        return InfoBIMInitProcessState.NODE_DEPENDENCIES_READY.description(lang)

    def execute(self, context: CliContextPort) -> Dict[str, Any]:
        root_path: Path = StorageBootstrap.get_init_root_path(context=context)
        CheckedRepair.ensure(
            check_node_dependencies_ready,
            hotfix_node_dependencies_ready,
            root_path,
            "the npm packages of the InfoBIM Node scripts",
        )
        return {
            "resulting_state": InfoBIMInitProcessState.NODE_DEPENDENCIES_READY,
        }
