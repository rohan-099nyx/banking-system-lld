"""
Factory Pattern implementation for creating bank accounts.
Encapsulates account creation logic and shields domain consumers from concrete constructor parameters.
"""

from decimal import Decimal
from typing import Optional
import uuid

from banking_system.domain.account import Account, AccountStatus
from banking_system.domain.savings_account import SavingsAccount
from banking_system.domain.current_account import CurrentAccount
from banking_system.domain.money import Money


class AccountFactory:
    """
    Factory responsible for instantiating different account subtypes with verified business defaults.
    """
    @staticmethod
    def create_savings_account(
        customer_id: str,
        initial_balance: Money,
        minimum_balance: Optional[Money] = None,
        interest_rate: Decimal = Decimal("0.04"),
        account_id: Optional[str] = None
    ) -> SavingsAccount:
        acc_id = account_id or f"SAV-{uuid.uuid4().hex[:8].upper()}"
        min_bal = minimum_balance or Money("500.00", initial_balance.currency)
        return SavingsAccount(
            account_id=acc_id,
            customer_id=customer_id,
            initial_balance=initial_balance,
            currency=initial_balance.currency,
            status=AccountStatus.ACTIVE,
            minimum_balance=min_bal,
            interest_rate=interest_rate
        )

    @staticmethod
    def create_current_account(
        customer_id: str,
        initial_balance: Optional[Money] = None,
        overdraft_limit: Optional[Money] = None,
        currency: str = "INR",
        account_id: Optional[str] = None
    ) -> CurrentAccount:
        acc_id = account_id or f"CUR-{uuid.uuid4().hex[:8].upper()}"
        bal = initial_balance or Money("0.00", currency)
        od_limit = overdraft_limit or Money("10000.00", currency)
        return CurrentAccount(
            account_id=acc_id,
            customer_id=customer_id,
            initial_balance=bal,
            currency=bal.currency,
            status=AccountStatus.ACTIVE,
            overdraft_limit=od_limit
        )
