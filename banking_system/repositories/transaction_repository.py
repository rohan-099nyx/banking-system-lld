"""
Transaction Repository Interface.
"""

from abc import ABC, abstractmethod
from typing import List, Optional
from banking_system.domain.transaction import Transaction


class TransactionRepository(ABC):
    """Abstract Repository contract for Transaction ledger persistence."""
    @abstractmethod
    def save(self, transaction: Transaction) -> None:
        """Records an immutable transaction to the ledger."""
        pass

    @abstractmethod
    def get_by_id(self, transaction_id: str) -> Optional[Transaction]:
        """Retrieves a transaction by ID."""
        pass

    @abstractmethod
    def get_by_account_id(self, account_id: str) -> List[Transaction]:
        """Retrieves all transactions associated with an account."""
        pass

    @abstractmethod
    def get_by_reference_id(self, reference_id: str) -> List[Transaction]:
        """Retrieves transactions by reference / idempotency key."""
        pass
