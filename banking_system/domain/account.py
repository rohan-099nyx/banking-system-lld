"""
Abstract Base Account entity and Account lifecycle state machine.
Enforces business invariants, thread-safety, and strict balance encapsulation.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
import threading
from typing import Optional

from banking_system.domain.money import Money
from banking_system.domain.transaction import Transaction, TransactionType, TransactionStatus
from banking_system.domain.exceptions import (
    AccountClosedException,
    AccountFrozenException,
    InvalidAccountStateException,
    InvalidAmountException,
)


class AccountStatus(Enum):
    ACTIVE = "ACTIVE"
    FROZEN = "FROZEN"
    CLOSED = "CLOSED"


class Account(ABC):
    """
    Abstract Base Class for all bank accounts.
    Manages identity, balance encapsulation, thread-level concurrency, and status lifecycle.
    """
    def __init__(
        self,
        account_id: str,
        customer_id: str,
        initial_balance: Optional[Money] = None,
        currency: str = "INR",
        status: AccountStatus = AccountStatus.ACTIVE,
        created_at: Optional[datetime] = None,
        allow_negative_balance: bool = False
    ):
        if not account_id or not account_id.strip():
            raise ValueError("Account ID cannot be empty.")
        if not customer_id or not customer_id.strip():
            raise ValueError("Customer ID cannot be empty.")

        self._account_id = account_id.strip()
        self._customer_id = customer_id.strip()
        self._currency = currency.upper()
        self._status = status
        self._created_at = created_at or datetime.now(timezone.utc)
        self._lock = threading.RLock()

        zero_money = Money("0.00", self._currency)
        if initial_balance is not None:
            if initial_balance.currency != self._currency:
                raise ValueError(f"Initial balance currency {initial_balance.currency} does not match account currency {self._currency}")
            if not allow_negative_balance and initial_balance.is_negative():
                raise InvalidAmountException("Initial balance cannot be negative.")
            self._balance = initial_balance
        else:
            self._balance = zero_money

    @property
    def account_id(self) -> str:
        return self._account_id

    @property
    def customer_id(self) -> str:
        return self._customer_id

    @property
    def currency(self) -> str:
        return self._currency

    @property
    def status(self) -> AccountStatus:
        with self._lock:
            return self._status

    @property
    def balance(self) -> Money:
        """Read-only property. Balance cannot be directly assigned from outside."""
        with self._lock:
            return self._balance

    @property
    def lock(self) -> threading.RLock:
        """Expose lock for multi-account lock ordering in transfer operations."""
        return self._lock

    @property
    def created_at(self) -> datetime:
        return self._created_at

    # --- Account Lifecycle State Transitions ---

    def freeze(self) -> None:
        """Transition account state to FROZEN."""
        with self._lock:
            if self._status == AccountStatus.CLOSED:
                raise InvalidAccountStateException("Cannot freeze a closed account.")
            self._status = AccountStatus.FROZEN

    def activate(self) -> None:
        """Activate a frozen account back to ACTIVE."""
        with self._lock:
            if self._status == AccountStatus.CLOSED:
                raise InvalidAccountStateException("Cannot activate a closed account. Closed is terminal.")
            self._status = AccountStatus.ACTIVE

    def close(self) -> None:
        """Close an account. Terminal state."""
        with self._lock:
            if self._status == AccountStatus.CLOSED:
                raise InvalidAccountStateException("Account is already closed.")
            self._status = AccountStatus.CLOSED

    # --- Financial Operations ---

    def _ensure_operational(self) -> None:
        """Validates that account is in an operable state."""
        if self._status == AccountStatus.CLOSED:
            raise AccountClosedException(f"Account {self._account_id} is closed.")
        if self._status == AccountStatus.FROZEN:
            raise AccountFrozenException(f"Account {self._account_id} is frozen.")

    def deposit(self, amount: Money, reference_id: Optional[str] = None, description: str = "Deposit") -> Transaction:
        """
        Deposits money into account.
        Thread-safe and guarded by state checks.
        """
        if not amount.is_positive():
            raise InvalidAmountException("Deposit amount must be strictly positive.")

        with self._lock:
            self._ensure_operational()
            if amount.currency != self._currency:
                raise ValueError(f"Cannot deposit {amount.currency} into {self._currency} account.")

            self._balance = self._balance + amount
            return Transaction.create(
                account_id=self._account_id,
                transaction_type=TransactionType.DEPOSIT,
                amount=amount,
                status=TransactionStatus.COMPLETED,
                reference_id=reference_id,
                description=description
            )

    def withdraw(self, amount: Money, reference_id: Optional[str] = None, description: str = "Withdrawal") -> Transaction:
        """
        Withdraws money from account after enforcing invariant checks.
        Thread-safe.
        """
        if not amount.is_positive():
            raise InvalidAmountException("Withdrawal amount must be strictly positive.")

        with self._lock:
            self._ensure_operational()
            if amount.currency != self._currency:
                raise ValueError(f"Cannot withdraw {amount.currency} from {self._currency} account.")

            # Validate subclass invariants (minimum balance, overdraft, etc.)
            self._validate_withdrawal_invariants(amount)

            self._balance = self._balance - amount
            return Transaction.create(
                account_id=self._account_id,
                transaction_type=TransactionType.WITHDRAWAL,
                amount=amount,
                status=TransactionStatus.COMPLETED,
                reference_id=reference_id,
                description=description
            )

    @abstractmethod
    def _validate_withdrawal_invariants(self, amount: Money) -> None:
        """Subclasses enforce specific financial invariants (e.g. overdraft, minimum balance)."""
        pass

    @abstractmethod
    def get_account_type(self) -> str:
        """Returns string representation of account type."""
        pass

    def __repr__(self) -> str:
        return f"{self.get_account_type()}(id={self._account_id!r}, balance={self._balance}, status={self._status.value})"
