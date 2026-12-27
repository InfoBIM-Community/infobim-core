from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort


class FederationPlaceCreateProcessStatePort(str, Enum):
    """
    Base enum contract for the place creation states.
    """


class FederationPlaceCreateStateEvaluatorPort(ABC):
    @abstractmethod
    def evaluate(
        self,
        context: CliContextPort,
    ) -> FederationPlaceCreateProcessStatePort:
        """
        Return the state creating this place is already in.
        """
        ...


class FederationPlaceCreateStateTransitionHandlerPort(ABC):
    @property
    @abstractmethod
    def current_state(self) -> FederationPlaceCreateProcessStatePort:
        ...

    @abstractmethod
    def can_transit_to(self, to_state: FederationPlaceCreateProcessStatePort) -> bool:
        ...

    @abstractmethod
    def perform_state_transition(
        self,
        to_state: FederationPlaceCreateProcessStatePort,
    ) -> None:
        ...

    @abstractmethod
    def validate_state_transition(
        self,
        from_state: FederationPlaceCreateProcessStatePort,
        to_state: FederationPlaceCreateProcessStatePort,
    ) -> bool:
        ...

    @abstractmethod
    def execute(self) -> Dict[str, Any]:
        """
        Execute the place creation machine and return the place created.
        """
        ...
