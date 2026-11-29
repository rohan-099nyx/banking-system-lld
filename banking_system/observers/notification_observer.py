"""
Observer Pattern implementation for asynchronous or decoupling notifications and audit logs.
"""

from abc import ABC, abstractmethod
from typing import List
from banking_system.domain.transaction import Transaction


class TransactionObserver(ABC):
    """Abstract observer interface for transaction events."""
    @abstractmethod
    def on_transaction_completed(self, transaction: Transaction) -> None:
        pass

    @abstractmethod
    def on_transaction_failed(self, transaction: Transaction) -> None:
        pass


class NotificationSubject:
    """Manages subscribers and dispatches transaction notifications."""
    def __init__(self):
        self._observers: List[TransactionObserver] = []

    def attach(self, observer: TransactionObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: TransactionObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify_completed(self, transaction: Transaction) -> None:
        for obs in self._observers:
            obs.on_transaction_completed(transaction)

    def notify_failed(self, transaction: Transaction) -> None:
        for obs in self._observers:
            obs.on_transaction_failed(transaction)


class AuditLogObserver(TransactionObserver):
    """Observer that records transaction events for audit trail."""
    def __init__(self):
        self.audit_log: List[str] = []

    def on_transaction_completed(self, transaction: Transaction) -> None:
        entry = (
            f"[AUDIT SUCCESS] TxID: {transaction.transaction_id} | "
            f"Account: {transaction.account_id} | Type: {transaction.type.value} | "
            f"Amount: {transaction.amount} | Ref: {transaction.reference_id}"
        )
        self.audit_log.append(entry)

    def on_transaction_failed(self, transaction: Transaction) -> None:
        entry = (
            f"[AUDIT FAILED] TxID: {transaction.transaction_id} | "
            f"Account: {transaction.account_id} | Type: {transaction.type.value} | "
            f"Amount: {transaction.amount} | Reason: {transaction.failure_reason}"
        )
        self.audit_log.append(entry)


class EmailNotificationObserver(TransactionObserver):
    """Observer simulating email alerts to customers."""
    def __init__(self):
        self.sent_emails: List[dict] = []

    def on_transaction_completed(self, transaction: Transaction) -> None:
        self.sent_emails.append({
            "account_id": transaction.account_id,
            "subject": f"Transaction Alert: {transaction.type.value}",
            "body": f"Your transaction of {transaction.amount} was successful."
        })

    def on_transaction_failed(self, transaction: Transaction) -> None:
        self.sent_emails.append({
            "account_id": transaction.account_id,
            "subject": f"Transaction Failed: {transaction.type.value}",
            "body": f"Your transaction of {transaction.amount} failed: {transaction.failure_reason}"
        })
