"""
Current Account domain entity.
Supports configurable overdraft limits and high transaction throughput; does not accrue interest.
"""

from typing import Optional
from datetime import datetime

from banking_system.domain.account import Account, AccountStatus
from banking_system.domain.money import Money
from banking_system.domain.exceptions import InsufficientFundsException


class CurrentAccount(Account):
    """
    Current account (checking account) designed for businesses/individuals needing overdraft limits.
    """
    def __init__(
        self,
        account_id: str,
        customer_id: str,
        initial_balance: Optional[Money] = None,
        currency: str = "INR",
        status: AccountStatus = AccountStatus.ACTIVE,
        created_at: Optional[datetime] = None,
        overdraft_limit: Optional[Money] = None
    ):
        od_limit = overdraft_limit or Money("10000.00", currency.upper())
        if od_limit.currency != currency.upper():
            raise ValueError("Overdraft limit currency must match account currency.")
        if od_limit.is_negative():
            raise ValueError("Overdraft limit cannot be negative.")

        super().__init__(
            account_id=account_id,
            customer_id=customer_id,
            initial_balance=initial_balance,
            currency=currency,
            status=status,
            created_at=created_at,
            allow_negative_balance=True
        )
        self._overdraft_limit = od_limit

        # Validate that initial negative balance does not breach overdraft limit
        if self._balance.is_negative() and abs(self._balance) > self._overdraft_limit:
            raise InsufficientFundsException(
                f"Initial balance {self._balance} exceeds overdraft limit of {self._overdraft_limit}."
            )

    @property
    def overdraft_limit(self) -> Money:
        return self._overdraft_limit

    def _validate_withdrawal_invariants(self, amount: Money) -> None:
        # Available funds = current balance + overdraft limit
        available = self._balance + self._overdraft_limit
        if amount > available:
            raise InsufficientFundsException(
                f"Withdrawal of {amount} exceeds available funds ({available}, including overdraft {self._overdraft_limit})."
            )

    def get_account_type(self) -> str:
        return "CurrentAccount"
