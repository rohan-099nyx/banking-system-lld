"""
Thread-safe In-Memory implementations of Account and Transaction repositories.
Ideal for unit testing and local in-memory operation.
"""

from typing import Dict, List, Optional
import threading

from banking_system.domain.account import Account
from banking_system.domain.transaction import Transaction
from banking_system.repositories.account_repository import AccountRepository
from banking_system.repositories.transaction_repository import TransactionRepository


class InMemoryAccountRepository(AccountRepository):
    """In-memory storage for bank accounts with thread-safe dictionary access."""
    def __init__(self):
        self._accounts: Dict[str, Account] = {}
        self._lock = threading.Lock()

    def save(self, account: Account) -> None:
        with self._lock:
            if account.account_id in self._accounts:
                raise ValueError(f"Account {account.account_id} already exists.")
            self._accounts[account.account_id] = account

    def get_by_id(self, account_id: str) -> Optional[Account]:
        with self._lock:
            return self._accounts.get(account_id)

    def get_by_customer_id(self, customer_id: str) -> List[Account]:
        with self._lock:
            return [acc for acc in self._accounts.values() if acc.customer_id == customer_id]

    def update(self, account: Account) -> None:
        with self._lock:
            if account.account_id not in self._accounts:
                raise ValueError(f"Cannot update non-existent account {account.account_id}.")
            self._accounts[account.account_id] = account

    def all(self) -> List[Account]:
        with self._lock:
            return list(self._accounts.values())


class InMemoryTransactionRepository(TransactionRepository):
    """In-memory storage for transaction ledger entries."""
    def __init__(self):
        self._transactions: Dict[str, Transaction] = {}
        self._lock = threading.Lock()

    def save(self, transaction: Transaction) -> None:
        with self._lock:
            self._transactions[transaction.transaction_id] = transaction

    def get_by_id(self, transaction_id: str) -> Optional[Transaction]:
        with self._lock:
            return self._transactions.get(transaction_id)

    def get_by_account_id(self, account_id: str) -> List[Transaction]:
        with self._lock:
            # Sorted chronologically
            txs = [tx for tx in self._transactions.values() if tx.account_id == account_id]
            return sorted(txs, key=lambda x: x.timestamp)

    def get_by_reference_id(self, reference_id: str) -> List[Transaction]:
        with self._lock:
            return [tx for tx in self._transactions.values() if tx.reference_id == reference_id]
