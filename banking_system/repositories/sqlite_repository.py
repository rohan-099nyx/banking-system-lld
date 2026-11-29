"""
Production-style SQLite persistence implementation of Account and Transaction repositories.
Guarantees precision by storing exact Decimal string values rather than floating point numbers.
"""

from datetime import datetime, timezone
from decimal import Decimal
import sqlite3
import threading
from typing import List, Optional

from banking_system.domain.account import Account, AccountStatus
from banking_system.domain.savings_account import SavingsAccount
from banking_system.domain.current_account import CurrentAccount
from banking_system.domain.transaction import Transaction, TransactionType, TransactionStatus
from banking_system.domain.money import Money
from banking_system.repositories.account_repository import AccountRepository
from banking_system.repositories.transaction_repository import TransactionRepository


class SQLiteRepository(AccountRepository, TransactionRepository):
    """
    Combined SQLite implementation providing persistence for Accounts and Transactions
    with atomic ACID guarantees.
    """
    def __init__(self, db_path: str = ":memory:"):
        self._db_path = db_path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._create_schema()

    def _create_schema(self) -> None:
        with self._lock, self._conn:
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    account_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL,
                    account_type TEXT NOT NULL,
                    balance TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    status TEXT NOT NULL,
                    minimum_balance TEXT,
                    interest_rate TEXT,
                    overdraft_limit TEXT,
                    created_at TEXT NOT NULL
                );
            """)
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    transaction_id TEXT PRIMARY KEY,
                    account_id TEXT NOT NULL,
                    type TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    status TEXT NOT NULL,
                    reference_id TEXT,
                    description TEXT,
                    failure_reason TEXT,
                    FOREIGN KEY (account_id) REFERENCES accounts(account_id)
                );
            """)
            self._conn.execute("CREATE INDEX IF NOT EXISTS idx_tx_account ON transactions(account_id);")
            self._conn.execute("CREATE INDEX IF NOT EXISTS idx_tx_ref ON transactions(reference_id);")

    # --- AccountRepository Implementation ---

    def save(self, account: Account) -> None:
        with self._lock, self._conn:
            min_bal = str(account.minimum_balance.amount) if isinstance(account, SavingsAccount) else None
            int_rate = str(account.interest_rate) if isinstance(account, SavingsAccount) else None
            overdraft = str(account.overdraft_limit.amount) if isinstance(account, CurrentAccount) else None

            self._conn.execute(
                """
                INSERT INTO accounts (
                    account_id, customer_id, account_type, balance, currency,
                    status, minimum_balance, interest_rate, overdraft_limit, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    account.account_id,
                    account.customer_id,
                    account.get_account_type(),
                    str(account.balance.amount),
                    account.currency,
                    account.status.value,
                    min_bal,
                    int_rate,
                    overdraft,
                    account.created_at.isoformat()
                )
            )

    def _row_to_account(self, row: sqlite3.Row) -> Account:
        currency = row["currency"]
        balance = Money(Decimal(row["balance"]), currency)
        status = AccountStatus(row["status"])
        created_at = datetime.fromisoformat(row["created_at"])
        acc_type = row["account_type"]

        if acc_type == "SavingsAccount":
            min_bal = Money(Decimal(row["minimum_balance"]), currency) if row["minimum_balance"] else Money("500.00", currency)
            int_rate = Decimal(row["interest_rate"]) if row["interest_rate"] else Decimal("0.04")
            return SavingsAccount(
                account_id=row["account_id"],
                customer_id=row["customer_id"],
                initial_balance=balance,
                currency=currency,
                status=status,
                created_at=created_at,
                minimum_balance=min_bal,
                interest_rate=int_rate
            )
        elif acc_type == "CurrentAccount":
            overdraft = Money(Decimal(row["overdraft_limit"]), currency) if row["overdraft_limit"] else Money("10000.00", currency)
            return CurrentAccount(
                account_id=row["account_id"],
                customer_id=row["customer_id"],
                initial_balance=balance,
                currency=currency,
                status=status,
                created_at=created_at,
                overdraft_limit=overdraft
            )
        else:
            raise ValueError(f"Unknown account type in database: {acc_type}")

    def get_by_id(self, account_id: str) -> Optional[Account]:
        with self._lock:
            cur = self._conn.execute("SELECT * FROM accounts WHERE account_id = ?", (account_id,))
            row = cur.fetchone()
            if not row:
                return None
            return self._row_to_account(row)

    def get_by_customer_id(self, customer_id: str) -> List[Account]:
        with self._lock:
            cur = self._conn.execute("SELECT * FROM accounts WHERE customer_id = ?", (customer_id,))
            rows = cur.fetchall()
            return [self._row_to_account(r) for r in rows]

    def update(self, account: Account) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                """
                UPDATE accounts 
                SET balance = ?, status = ?
                WHERE account_id = ?
                """,
                (str(account.balance.amount), account.status.value, account.account_id)
            )

    def all(self) -> List[Account]:
        with self._lock:
            cur = self._conn.execute("SELECT * FROM accounts")
            return [self._row_to_account(r) for r in cur.fetchall()]

    # --- TransactionRepository Implementation ---

    def save_transaction(self, transaction: Transaction) -> None:
        """Alias for save to satisfy both interfaces."""
        self.save_tx(transaction)

    def save(self, item) -> None:
        if isinstance(item, Account):
            self.save_account(item)
        elif isinstance(item, Transaction):
            self.save_tx(item)
        else:
            raise TypeError(f"Unsupported item type: {type(item)}")

    def save_account(self, account: Account) -> None:
        # direct call to account save
        with self._lock, self._conn:
            min_bal = str(account.minimum_balance.amount) if isinstance(account, SavingsAccount) else None
            int_rate = str(account.interest_rate) if isinstance(account, SavingsAccount) else None
            overdraft = str(account.overdraft_limit.amount) if isinstance(account, CurrentAccount) else None

            self._conn.execute(
                """
                INSERT OR REPLACE INTO accounts (
                    account_id, customer_id, account_type, balance, currency,
                    status, minimum_balance, interest_rate, overdraft_limit, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    account.account_id,
                    account.customer_id,
                    account.get_account_type(),
                    str(account.balance.amount),
                    account.currency,
                    account.status.value,
                    min_bal,
                    int_rate,
                    overdraft,
                    account.created_at.isoformat()
                )
            )

    def save_tx(self, transaction: Transaction) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO transactions (
                    transaction_id, account_id, type, amount, currency,
                    timestamp, status, reference_id, description, failure_reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    transaction.transaction_id,
                    transaction.account_id,
                    transaction.type.value,
                    str(transaction.amount.amount),
                    transaction.amount.currency,
                    transaction.timestamp.isoformat(),
                    transaction.status.value,
                    transaction.reference_id,
                    transaction.description,
                    transaction.failure_reason
                )
            )

    def get_transaction_by_id(self, transaction_id: str) -> Optional[Transaction]:
        return self.get_by_id_tx(transaction_id)

    def get_by_id_tx(self, transaction_id: str) -> Optional[Transaction]:
        with self._lock:
            cur = self._conn.execute("SELECT * FROM transactions WHERE transaction_id = ?", (transaction_id,))
            row = cur.fetchone()
            if not row:
                return None
            return self._row_to_tx(row)

    def _row_to_tx(self, row: sqlite3.Row) -> Transaction:
        amount = Money(Decimal(row["amount"]), row["currency"])
        timestamp = datetime.fromisoformat(row["timestamp"])
        return Transaction(
            transaction_id=row["transaction_id"],
            account_id=row["account_id"],
            type=TransactionType(row["type"]),
            amount=amount,
            timestamp=timestamp,
            status=TransactionStatus(row["status"]),
            reference_id=row["reference_id"],
            description=row["description"] or "",
            failure_reason=row["failure_reason"]
        )

    def get_by_account_id(self, account_id: str) -> List[Transaction]:
        with self._lock:
            cur = self._conn.execute(
                "SELECT * FROM transactions WHERE account_id = ? ORDER BY timestamp ASC",
                (account_id,)
            )
            return [self._row_to_tx(r) for r in cur.fetchall()]

    def get_by_reference_id(self, reference_id: str) -> List[Transaction]:
        with self._lock:
            cur = self._conn.execute(
                "SELECT * FROM transactions WHERE reference_id = ?",
                (reference_id,)
            )
            return [self._row_to_tx(r) for r in cur.fetchall()]

    def close_connection(self) -> None:
        with self._lock:
            self._conn.close()
