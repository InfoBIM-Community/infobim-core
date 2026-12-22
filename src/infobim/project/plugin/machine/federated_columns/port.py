from abc import ABC, abstractmethod
from enum import Enum

from ontobdc.cli.domain.response.command import CommandResponse


class FederatedColumnsProcessStatePort(str, Enum):
    """
    Base enum contract for the states of the listing of the columns of an IFC class.
    """


class FederatedColumnsStateTransitionHandlerPort(ABC):
    @abstractmethod
    def execute(self) -> CommandResponse:
        """
        List the property sets, and the properties of each, that apply to the IFC class.
        """
        ...
