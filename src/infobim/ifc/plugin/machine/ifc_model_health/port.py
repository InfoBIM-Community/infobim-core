from abc import ABC, abstractmethod
from enum import Enum

from ontobdc.cli.domain.response.command import CommandResponse


class IfcModelHealthProcessStatePort(str, Enum):
    """
    Base enum contract for the states of the validation of an IFC model.
    """


class IfcModelHealthStateTransitionHandlerPort(ABC):
    @abstractmethod
    def execute(self) -> CommandResponse:
        """
        Check the health of the IFC model.
        """
        ...
