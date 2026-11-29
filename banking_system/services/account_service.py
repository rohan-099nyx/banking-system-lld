"""
Account Service: Manages account lifecycle, lookups, and account-level status operations.
"""

from decimal import Decimal
from typing import List, Optional
from banking_system.domain.account import Account, AccountStatus
from banking_system.domain.savings_account import SavingsAccount
from banking_system.domain.current_account import CurrentAccount
from banking_system.domain.money import Money
from banking_system.domain.exceptions import AccountNotFoundException
from banking_system.factories.account_factory import AccountFactory
from banking_system.repositories.account_repository import AccountRepository


class AccountService:
    def __init__(self, account_repository: AccountRepository):
        self._account_repo = account_repository

    def create_savings_account(
        self,
        customer_id: str,
        initial_balance: Money,
        minimum_balance: Optional[Money] = None,
        interest_rate: Decimal = Decimal("0.04"),
        account_id: Optional[str] = None
    ) -> SavingsAccount:
        account = AccountFactory.create_savings_account(
            customer_id=customer_id,
            initial_balance=initial_balance,
            minimum_balance=minimum_balance,
            interest_rate=interest_rate,
            account_id=account_id
        )
        self._account_repo.save(account)
        return account

    def create_current_account(
        self,
        customer_id: str,
        initial_balance: Optional[Money] = None,
        overdraft_limit: Optional[Money] = None,
        currency: str = "INR",
        account_id: Optional[str] = None
    ) -> CurrentAccount:
        account = AccountFactory.create_current_account(
            customer_id=customer_id,
            initial_balance=initial_balance,
            overdraft_limit=overdraft_limit,
            currency=currency,
            account_id=account_id
        )
        self._account_repo.save(account)
        return account

    def get_account(self, account_id: str) -> Account:
        account = self._account_repo.get_by_id(account_id)
        if not account:
            raise AccountNotFoundException(f"Account {account_id} does not exist.")
        return account

    def get_accounts_by_customer(self, customer_id: str) -> List[Account]:
        return self._account_repo.get_by_customer_id(customer_id)

    def freeze_account(self, account_id: str) -> None:
        account = self.get_account(account_id)
        account.freeze()
        self._account_repo.update(account)

    def activate_account(self, account_id: str) -> None:
        account = self.get_account(account_id)
        account.activate()
        self._account_repo.update(account)

    def close_account(self, account_id: str) -> None:
        account = self.get_account(account_id)
        account.close()
        self._account_repo.update(account)
