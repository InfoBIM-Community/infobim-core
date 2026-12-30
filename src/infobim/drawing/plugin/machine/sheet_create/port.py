from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort


class SheetCreateProcessStatePort(str, Enum):
    """
    Base enum contract for the Create a drawing sheet in the federated IFC from a sheet template. states.
    """


class SheetCreateStateEvaluatorPort(ABC):
    @abstractmethod
    def evaluate(
        self,
        context: CliContextPort,
    ) -> SheetCreateProcessStatePort:
        """
        Return the state this process is already in.
        """
        ...


class SheetCreateStateTransitionHandlerPort(ABC):
    @property
    @abstractmethod
    def current_state(self) -> SheetCreateProcessStatePort:
        ...

    @abstractmethod
    def can_transit_to(self, to_state: SheetCreateProcessStatePort) -> bool:
        ...

    @abstractmethod
    def perform_state_transition(
        self,
        to_state: SheetCreateProcessStatePort,
    ) -> None:
        ...

    @abstractmethod
    def validate_state_transition(
        self,
        from_state: SheetCreateProcessStatePort,
        to_state: SheetCreateProcessStatePort,
    ) -> bool:
        ...

    @abstractmethod
    def execute(self) -> Dict[str, Any]:
        """
        Execute the machine and return its result.
        """
        ...
