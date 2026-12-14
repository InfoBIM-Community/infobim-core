from abc import ABC, abstractmethod
from enum import Enum

from ontobdc.cli.domain.response.command import CommandResponse


class IfcModelFederateProcessStatePort(str, Enum):
    """
    Base enum contract for the states of the federation of the elements of an IFC model of a project.
    """


class IfcModelFederateStateTransitionHandlerPort(ABC):
    @abstractmethod
    def execute(self) -> CommandResponse:
        """
        Federate every IfcElement of an IFC model of the project.
        """
        ...
