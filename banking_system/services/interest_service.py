"""
Interest Service: Calculates and credits interest to savings accounts.
Uses Strategy Pattern to allow dynamic calculation algorithms.
"""

from typing import List, Optional
from banking_system.domain.account import AccountStatus
from banking_system.domain.savings_account import SavingsAccount
from banking_system.domain.transaction import Transaction, TransactionType, TransactionStatus
from banking_system.domain.exceptions import AccountNotFoundException
from banking_system.repositories.account_repository import AccountRepository
from banking_system.repositories.transaction_repository import TransactionRepository
from banking_system.strategies.interest_strategy import InterestStrategy, SimpleInterestStrategy


class InterestService:
    def __init__(
        self,
        account_repository: AccountRepository,
        transaction_repository: TransactionRepository,
        default_strategy: Optional[InterestStrategy] = None
    ):
        self._account_repo = account_repository
        self._tx_repo = transaction_repository
        self._default_strategy = default_strategy

    def apply_interest(
        self,
        account_id: str,
        custom_strategy: Optional[InterestStrategy] = None
    ) -> Transaction:
        account = self._account_repo.get_by_id(account_id)
        if not account:
            raise AccountNotFoundException(f"Account {account_id} not found.")

        if not isinstance(account, SavingsAccount):
            raise TypeError(f"Account {account_id} is of type {type(account).__name__}; interest applies only to SavingsAccount.")

        with account.lock:
            if account.status != AccountStatus.ACTIVE:
                raise ValueError(f"Cannot apply interest to account {account_id} with status {account.status.value}")

            # Determine strategy
            strategy = custom_strategy or self._default_strategy or SimpleInterestStrategy(account.interest_rate)
            interest_amount = strategy.calculate_interest(account.balance)

            if interest_amount.is_positive():
                tx = account.deposit(interest_amount, description=f"Interest credited ({strategy.__class__.__name__})")
                # Mutate type for accurate financial ledger categorization
                interest_tx = Transaction.create(
                    account_id=account.account_id,
                    transaction_type=TransactionType.INTEREST,
                    amount=interest_amount,
                    status=TransactionStatus.COMPLETED,
                    description=f"Interest credited ({strategy.__class__.__name__})"
                )
                self._account_repo.update(account)
                self._tx_repo.save(interest_tx)
                return interest_tx
            else:
                zero_tx = Transaction.create(
                    account_id=account.account_id,
                    transaction_type=TransactionType.INTEREST,
                    amount=interest_amount,
                    status=TransactionStatus.COMPLETED,
                    description="Zero interest accrued."
                )
                self._tx_repo.save(zero_tx)
                return zero_tx
