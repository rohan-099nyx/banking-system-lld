"""
Account Repository Interface (DIP - Dependency Inversion Principle).
Defines persistence contract decoupled from concrete storage engine.
"""

from abc import ABC, abstractmethod
from typing import List, Optional
from banking_system.domain.account import Account


class AccountRepository(ABC):
    """Abstract Repository contract for Account persistence."""
    @abstractmethod
    def save(self, account: Account) -> None:
        """Persists a new account."""
        pass

    @abstractmethod
    def get_by_id(self, account_id: str) -> Optional[Account]:
        """Retrieves an account by its unique identifier."""
        pass

    @abstractmethod
    def get_by_customer_id(self, customer_id: str) -> List[Account]:
        """Retrieves all accounts belonging to a specific customer."""
        pass

    @abstractmethod
    def update(self, account: Account) -> None:
        """Updates an existing account's state and balance."""
        pass

    @abstractmethod
    def all(self) -> List[Account]:
        """Returns all accounts."""
        pass
