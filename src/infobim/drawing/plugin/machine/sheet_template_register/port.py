from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict

from ontobdc.cli.domain.port.context import CliContextPort


class SheetTemplateRegisterProcessStatePort(str, Enum):
    """
    Base enum contract for the Register a DXF sheet template as an entity of the project. states.
    """


class SheetTemplateRegisterStateEvaluatorPort(ABC):
    @abstractmethod
    def evaluate(
        self,
        context: CliContextPort,
    ) -> SheetTemplateRegisterProcessStatePort:
        """
        Return the state this process is already in.
        """
        ...


class SheetTemplateRegisterStateTransitionHandlerPort(ABC):
    @property
    @abstractmethod
    def current_state(self) -> SheetTemplateRegisterProcessStatePort:
        ...

    @abstractmethod
    def can_transit_to(self, to_state: SheetTemplateRegisterProcessStatePort) -> bool:
        ...

    @abstractmethod
    def perform_state_transition(
        self,
        to_state: SheetTemplateRegisterProcessStatePort,
    ) -> None:
        ...

    @abstractmethod
    def validate_state_transition(
        self,
        from_state: SheetTemplateRegisterProcessStatePort,
        to_state: SheetTemplateRegisterProcessStatePort,
    ) -> bool:
        ...

    @abstractmethod
    def execute(self) -> Dict[str, Any]:
        """
        Execute the machine and return its result.
        """
        ...
