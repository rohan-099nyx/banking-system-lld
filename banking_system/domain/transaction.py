"""
Domain Entity representing a financial Transaction.
Every financial action in the banking system creates an immutable transaction record.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Optional
import uuid
from banking_system.domain.money import Money


class TransactionType(Enum):
    DEPOSIT = "DEPOSIT"
    WITHDRAWAL = "WITHDRAWAL"
    TRANSFER_DEBIT = "TRANSFER_DEBIT"
    TRANSFER_CREDIT = "TRANSFER_CREDIT"
    INTEREST = "INTEREST"
    FEE = "FEE"


class TransactionStatus(Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    REVERSED = "REVERSED"


@dataclass(frozen=True)
class Transaction:
    """
    Immutable representation of an individual banking transaction for auditability and ledger tracking.
    """
    transaction_id: str
    account_id: str
    type: TransactionType
    amount: Money
    timestamp: datetime
    status: TransactionStatus
    reference_id: Optional[str] = None
    description: str = ""
    failure_reason: Optional[str] = None

    @classmethod
    def create(
        cls,
        account_id: str,
        transaction_type: TransactionType,
        amount: Money,
        status: TransactionStatus = TransactionStatus.COMPLETED,
        reference_id: Optional[str] = None,
        description: str = "",
        failure_reason: Optional[str] = None,
        transaction_id: Optional[str] = None,
        timestamp: Optional[datetime] = None
    ) -> "Transaction":
        return cls(
            transaction_id=transaction_id or str(uuid.uuid4()),
            account_id=account_id,
            type=transaction_type,
            amount=amount,
            timestamp=timestamp or datetime.now(timezone.utc),
            status=status,
            reference_id=reference_id,
            description=description,
            failure_reason=failure_reason
        )
