from abc import ABC, abstractmethod
from enum import Enum

from ontobdc.cli.domain.response.command import CommandResponse


class IfcClassDescribeProcessStatePort(str, Enum):
    """
    Base enum contract for the states of the description of an IFC class.
    """


class IfcClassDescribeStateTransitionHandlerPort(ABC):
    @abstractmethod
    def execute(self) -> CommandResponse:
        """
        Describe the IFC class: its attributes and the property sets that apply to it.
        """
        ...
