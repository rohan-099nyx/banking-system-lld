"""
Banking Service: Central Façade orchestrating all banking domains, services, and observers.
"""

from decimal import Decimal
from typing import Dict, List, Optional, Tuple
import uuid

from banking_system.domain.customer import Customer
from banking_system.domain.account import Account
from banking_system.domain.savings_account import SavingsAccount
from banking_system.domain.current_account import CurrentAccount
from banking_system.domain.transaction import Transaction, TransactionType, TransactionStatus
from banking_system.domain.money import Money
from banking_system.domain.exceptions import (
    CustomerNotFoundException,
    AccountNotFoundException,
)
from banking_system.repositories.account_repository import AccountRepository
from banking_system.repositories.transaction_repository import TransactionRepository
from banking_system.services.account_service import AccountService
from banking_system.services.transfer_service import TransferService
from banking_system.services.interest_service import InterestService
from banking_system.strategies.fee_strategy import FeeStrategy, ZeroFeeStrategy
from banking_system.strategies.interest_strategy import InterestStrategy
from banking_system.observers.notification_observer import NotificationSubject, TransactionObserver


class BankingService:
    def __init__(
        self,
        account_repository: AccountRepository,
        transaction_repository: TransactionRepository,
        fee_strategy: Optional[FeeStrategy] = None,
        notification_subject: Optional[NotificationSubject] = None
    ):
        self._account_repo = account_repository
        self._tx_repo = transaction_repository
        self._fee_strategy = fee_strategy or ZeroFeeStrategy()
        self._notification_subject = notification_subject or NotificationSubject()

        self._customers: Dict[str, Customer] = {}

        self._account_service = AccountService(self._account_repo)
        self._transfer_service = TransferService(
            self._account_repo, self._tx_repo, self._notification_subject
        )
        self._interest_service = InterestService(self._account_repo, self._tx_repo)

    # --- Customer Registration ---

    def register_customer(
        self,
        name: str,
        email: str,
        phone: Optional[str] = None,
        customer_id: Optional[str] = None
    ) -> Customer:
        cid = customer_id or f"CUST-{uuid.uuid4().hex[:8].upper()}"
        customer = Customer(customer_id=cid, name=name, email=email, phone=phone)
        self._customers[cid] = customer
        return customer

    def get_customer(self, customer_id: str) -> Customer:
        if customer_id not in self._customers:
            raise CustomerNotFoundException(f"Customer {customer_id} not found.")
        return self._customers[customer_id]

    # --- Account Operations ---

    def create_savings_account(
        self,
        customer_id: str,
        initial_balance: Money,
        minimum_balance: Optional[Money] = None,
        interest_rate: Decimal = Decimal("0.04"),
        account_id: Optional[str] = None
    ) -> SavingsAccount:
        self.get_customer(customer_id)  # verify existence
        return self._account_service.create_savings_account(
            customer_id=customer_id,
            initial_balance=initial_balance,
            minimum_balance=minimum_balance,
            interest_rate=interest_rate,
            account_id=account_id
        )

    def create_current_account(
        self,
        customer_id: str,
        initial_balance: Optional[Money] = None,
        overdraft_limit: Optional[Money] = None,
        currency: str = "INR",
        account_id: Optional[str] = None
    ) -> CurrentAccount:
        self.get_customer(customer_id)  # verify existence
        return self._account_service.create_current_account(
            customer_id=customer_id,
            initial_balance=initial_balance,
            overdraft_limit=overdraft_limit,
            currency=currency,
            account_id=account_id
        )

    def get_account(self, account_id: str) -> Account:
        return self._account_service.get_account(account_id)

    def get_balance(self, account_id: str) -> Money:
        account = self.get_account(account_id)
        return account.balance

    def freeze_account(self, account_id: str) -> None:
        self._account_service.freeze_account(account_id)

    def activate_account(self, account_id: str) -> None:
        self._account_service.activate_account(account_id)

    def close_account(self, account_id: str) -> None:
        self._account_service.close_account(account_id)

    # --- Financial Operations ---

    def deposit(self, account_id: str, amount: Money, reference_id: Optional[str] = None) -> Transaction:
        account = self.get_account(account_id)
        try:
            tx = account.deposit(amount=amount, reference_id=reference_id)
            self._account_repo.update(account)
            self._tx_repo.save(tx)
            self._notification_subject.notify_completed(tx)
            return tx
        except Exception as e:
            failed_tx = Transaction.create(
                account_id=account_id,
                transaction_type=TransactionType.DEPOSIT,
                amount=amount,
                status=TransactionStatus.FAILED,
                reference_id=reference_id,
                failure_reason=str(e)
            )
            self._tx_repo.save(failed_tx)
            self._notification_subject.notify_failed(failed_tx)
            raise e

    def withdraw(self, account_id: str, amount: Money, reference_id: Optional[str] = None) -> Transaction:
        account = self.get_account(account_id)
        try:
            # Apply fees if any
            fee = self._fee_strategy.calculate_fee(amount, account.balance)
            total_withdrawal = amount + fee if fee.is_positive() else amount

            tx = account.withdraw(
                amount=total_withdrawal,
                reference_id=reference_id,
                description=f"Withdrawal of {amount}" + (f" + Fee {fee}" if fee.is_positive() else "")
            )
            self._account_repo.update(account)
            self._tx_repo.save(tx)
            self._notification_subject.notify_completed(tx)
            return tx
        except Exception as e:
            failed_tx = Transaction.create(
                account_id=account_id,
                transaction_type=TransactionType.WITHDRAWAL,
                amount=amount,
                status=TransactionStatus.FAILED,
                reference_id=reference_id,
                failure_reason=str(e)
            )
            self._tx_repo.save(failed_tx)
            self._notification_subject.notify_failed(failed_tx)
            raise e

    def transfer(
        self,
        from_account_id: str,
        to_account_id: str,
        amount: Money,
        idempotency_key: Optional[str] = None
    ) -> Tuple[Transaction, Transaction]:
        return self._transfer_service.transfer(
            from_account_id=from_account_id,
            to_account_id=to_account_id,
            amount=amount,
            idempotency_key=idempotency_key
        )

    def apply_interest(self, account_id: str, custom_strategy: Optional[InterestStrategy] = None) -> Transaction:
        return self._interest_service.apply_interest(account_id, custom_strategy)

    def get_transaction_history(self, account_id: str) -> List[Transaction]:
        self.get_account(account_id)  # verify existence
        return self._tx_repo.get_by_account_id(account_id)

    # --- Observers ---

    def register_observer(self, observer: TransactionObserver) -> None:
        self._notification_subject.attach(observer)
