from abc import ABC, abstractmethod
from enum import Enum

from ontobdc.cli.domain.response.command import CommandResponse


class IfcElementFederateProcessStatePort(str, Enum):
    """
    Base enum contract for the states of the federation of an IFC element of a project.
    """


class IfcElementFederateStateTransitionHandlerPort(ABC):
    @abstractmethod
    def execute(self) -> CommandResponse:
        """
        Federate the IFC element of the project.
        """
        ...
