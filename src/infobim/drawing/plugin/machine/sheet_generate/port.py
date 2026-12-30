from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort


class SheetGenerateProcessStatePort(str, Enum):
    """
    Base enum contract for the Generate the filled DXF of a drawing sheet. states.
    """


class SheetGenerateStateEvaluatorPort(ABC):
    @abstractmethod
    def evaluate(
        self,
        context: CliContextPort,
    ) -> SheetGenerateProcessStatePort:
        """
        Return the state this process is already in.
        """
        ...


class SheetGenerateStateTransitionHandlerPort(ABC):
    @property
    @abstractmethod
    def current_state(self) -> SheetGenerateProcessStatePort:
        ...

    @abstractmethod
    def can_transit_to(self, to_state: SheetGenerateProcessStatePort) -> bool:
        ...

    @abstractmethod
    def perform_state_transition(
        self,
        to_state: SheetGenerateProcessStatePort,
    ) -> None:
        ...

    @abstractmethod
    def validate_state_transition(
        self,
        from_state: SheetGenerateProcessStatePort,
        to_state: SheetGenerateProcessStatePort,
    ) -> bool:
        ...

    @abstractmethod
    def execute(self) -> Dict[str, Any]:
        """
        Execute the machine and return its result.
        """
        ...
