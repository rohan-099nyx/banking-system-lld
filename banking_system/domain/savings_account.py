"""
Savings Account domain entity.
Supports configurable minimum balance and interest generation; prohibits overdrafts.
"""

from decimal import Decimal
from typing import Optional
from datetime import datetime

from banking_system.domain.account import Account, AccountStatus
from banking_system.domain.money import Money
from banking_system.domain.exceptions import MinimumBalanceBreachedException, InsufficientFundsException


class SavingsAccount(Account):
    """
    Savings account with interest accrual and mandatory minimum balance.
    Prohibits overdrafts.
    """
    def __init__(
        self,
        account_id: str,
        customer_id: str,
        initial_balance: Optional[Money] = None,
        currency: str = "INR",
        status: AccountStatus = AccountStatus.ACTIVE,
        created_at: Optional[datetime] = None,
        minimum_balance: Optional[Money] = None,
        interest_rate: Decimal = Decimal("0.04")
    ):
        super().__init__(
            account_id=account_id,
            customer_id=customer_id,
            initial_balance=initial_balance,
            currency=currency,
            status=status,
            created_at=created_at
        )
        self._minimum_balance = minimum_balance or Money("500.00", self._currency)
        if self._minimum_balance.currency != self._currency:
            raise ValueError("Minimum balance currency must match account currency.")
        if self._balance < self._minimum_balance:
            raise MinimumBalanceBreachedException(
                f"Initial balance {self._balance} cannot be lower than minimum balance {self._minimum_balance}."
            )
        self._interest_rate = interest_rate

    @property
    def minimum_balance(self) -> Money:
        return self._minimum_balance

    @property
    def interest_rate(self) -> Decimal:
        return self._interest_rate

    def _validate_withdrawal_invariants(self, amount: Money) -> None:
        remaining = self._balance - amount
        if remaining < self._minimum_balance:
            raise MinimumBalanceBreachedException(
                f"Withdrawal of {amount} would breach minimum balance requirement of {self._minimum_balance}. "
                f"Current balance: {self._balance}"
            )

    def get_account_type(self) -> str:
        return "SavingsAccount"
