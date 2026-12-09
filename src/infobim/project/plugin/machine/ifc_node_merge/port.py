from abc import ABC, abstractmethod
from enum import Enum

from ontobdc.cli.domain.response.command import CommandResponse


class IfcNodeMergeProcessStatePort(str, Enum):
    """
    Base enum contract for the states of the joining of the federated elements under a node of the spatial hierarchy of a project.
    """


class IfcNodeMergeStateTransitionHandlerPort(ABC):
    @abstractmethod
    def execute(self) -> CommandResponse:
        """
        Join the federated elements under the node in one IFC file.
        """
        ...
