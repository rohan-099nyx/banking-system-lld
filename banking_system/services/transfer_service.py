"""
Transfer Service: Orchestrates atomic fund transfers between accounts.
Enforces deadlock-free lock ordering, idempotency, and transactional consistency.
"""

from typing import Optional, Tuple
import uuid

from banking_system.domain.money import Money
from banking_system.domain.transaction import Transaction, TransactionType, TransactionStatus
from banking_system.domain.exceptions import (
    AccountNotFoundException,
    DuplicateTransactionException,
    InvalidAmountException,
    TransferFailedException,
)
from banking_system.repositories.account_repository import AccountRepository
from banking_system.repositories.transaction_repository import TransactionRepository
from banking_system.observers.notification_observer import NotificationSubject


class TransferService:
    def __init__(
        self,
        account_repository: AccountRepository,
        transaction_repository: TransactionRepository,
        notification_subject: Optional[NotificationSubject] = None
    ):
        self._account_repo = account_repository
        self._tx_repo = transaction_repository
        self._notification_subject = notification_subject or NotificationSubject()

    def transfer(
        self,
        from_account_id: str,
        to_account_id: str,
        amount: Money,
        idempotency_key: Optional[str] = None,
        description: str = "Funds Transfer"
    ) -> Tuple[Transaction, Transaction] :
        """
        Executes an atomic transfer between two accounts.
        Guarantees:
        1. Thread-safe deadlock-free lock acquisition (Lock Ordering).
        2. Idempotency against duplicated requests.
        3. All-or-nothing atomicity (debit rolled back if credit fails).
        """
        if from_account_id == to_account_id:
            raise InvalidAmountException("Source and destination accounts cannot be identical.")

        if not amount.is_positive():
            raise InvalidAmountException("Transfer amount must be strictly positive.")

        transfer_ref = idempotency_key or f"TRF-{uuid.uuid4().hex[:12].upper()}"

        # 1. Idempotency Verification
        if idempotency_key:
            existing_txs = self._tx_repo.get_by_reference_id(idempotency_key)
            if existing_txs:
                raise DuplicateTransactionException(
                    f"Transaction with idempotency key {idempotency_key} has already been processed."
                )

        # 2. Account Resolution
        from_acc = self._account_repo.get_by_id(from_account_id)
        if not from_acc:
            raise AccountNotFoundException(f"Source account {from_account_id} not found.")

        to_acc = self._account_repo.get_by_id(to_account_id)
        if not to_acc:
            raise AccountNotFoundException(f"Destination account {to_account_id} not found.")

        # 3. Deadlock Prevention via Global Lock Ordering
        # Order locks deterministically based on account_id
        first_acc, second_acc = (from_acc, to_acc) if from_acc.account_id < to_acc.account_id else (to_acc, from_acc)

        with first_acc.lock:
            with second_acc.lock:
                # 4. Atomic Execution & Rollback Handling
                try:
                    # Attempt Debit
                    debit_tx = from_acc.withdraw(
                        amount=amount,
                        reference_id=transfer_ref,
                        description=f"{description} to {to_account_id}"
                    )
                except Exception as debit_error:
                    # Create failed audit record
                    failed_tx = Transaction.create(
                        account_id=from_account_id,
                        transaction_type=TransactionType.TRANSFER_DEBIT,
                        amount=amount,
                        status=TransactionStatus.FAILED,
                        reference_id=transfer_ref,
                        failure_reason=str(debit_error)
                    )
                    self._tx_repo.save(failed_tx)
                    self._notification_subject.notify_failed(failed_tx)
                    raise debit_error

                try:
                    # Attempt Credit
                    credit_tx = to_acc.deposit(
                        amount=amount,
                        reference_id=transfer_ref,
                        description=f"{description} from {from_account_id}"
                    )
                except Exception as credit_error:
                    # ROLLBACK: Refund the debited amount immediately!
                    from_acc.deposit(
                        amount=amount,
                        reference_id=transfer_ref,
                        description=f"ROLLBACK: Transfer to {to_account_id} failed"
                    )
                    # Persist rolled back state
                    self._account_repo.update(from_acc)

                    failed_tx = Transaction.create(
                        account_id=to_account_id,
                        transaction_type=TransactionType.TRANSFER_CREDIT,
                        amount=amount,
                        status=TransactionStatus.FAILED,
                        reference_id=transfer_ref,
                        failure_reason=f"Credit failed: {credit_error}. Debited amount refunded."
                    )
                    self._tx_repo.save(failed_tx)
                    self._notification_subject.notify_failed(failed_tx)
                    raise TransferFailedException(
                        f"Transfer failed during credit to {to_account_id}. Debit refunded. Cause: {credit_error}"
                    ) from credit_error

                # Convert transaction types to TRANSFER_DEBIT and TRANSFER_CREDIT
                formal_debit_tx = Transaction.create(
                    account_id=from_account_id,
                    transaction_type=TransactionType.TRANSFER_DEBIT,
                    amount=amount,
                    status=TransactionStatus.COMPLETED,
                    reference_id=transfer_ref,
                    description=f"{description} to {to_account_id}",
                    transaction_id=debit_tx.transaction_id
                )
                formal_credit_tx = Transaction.create(
                    account_id=to_account_id,
                    transaction_type=TransactionType.TRANSFER_CREDIT,
                    amount=amount,
                    status=TransactionStatus.COMPLETED,
                    reference_id=transfer_ref,
                    description=f"{description} from {from_account_id}",
                    transaction_id=credit_tx.transaction_id
                )

                # Persist both account updates and ledger records
                self._account_repo.update(from_acc)
                self._account_repo.update(to_acc)
                self._tx_repo.save(formal_debit_tx)
                self._tx_repo.save(formal_credit_tx)

                # Broadcast completion to observers
                self._notification_subject.notify_completed(formal_debit_tx)
                self._notification_subject.notify_completed(formal_credit_tx)

                return formal_debit_tx, formal_credit_tx
