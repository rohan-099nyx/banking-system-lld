"""
Integration tests for persistence layers: InMemory and SQLite repositories.
"""

from decimal import Decimal
import pytest

from banking_system.domain.money import Money
from banking_system.domain.account import AccountStatus
from banking_system.domain.savings_account import SavingsAccount
from banking_system.domain.current_account import CurrentAccount
from banking_system.domain.transaction import Transaction, TransactionType, TransactionStatus
from banking_system.repositories.in_memory_repository import (
    InMemoryAccountRepository,
    InMemoryTransactionRepository,
)
from banking_system.repositories.sqlite_repository import SQLiteRepository


@pytest.mark.parametrize("repo_type", ["in_memory", "sqlite"])
def test_account_repository_crud(repo_type):
    if repo_type == "in_memory":
        account_repo = InMemoryAccountRepository()
    else:
        account_repo = SQLiteRepository(":memory:")

    # 1. Create and save savings account
    sav = SavingsAccount(
        account_id="SAV-101",
        customer_id="CUST-1",
        initial_balance=Money("5000.00", "INR"),
        minimum_balance=Money("1000.00", "INR"),
        interest_rate=Decimal("0.045")
    )
    account_repo.save(sav)

    # 2. Retrieve savings account
    loaded_sav = account_repo.get_by_id("SAV-101")
    assert loaded_sav is not None
    assert loaded_sav.account_id == "SAV-101"
    assert loaded_sav.customer_id == "CUST-1"
    assert loaded_sav.balance == Money("5000.00", "INR")
    assert loaded_sav.get_account_type() == "SavingsAccount"
    assert isinstance(loaded_sav, SavingsAccount)
    assert loaded_sav.minimum_balance == Money("1000.00", "INR")
    assert loaded_sav.interest_rate == Decimal("0.045")

    # 3. Create and save current account
    curr = CurrentAccount(
        account_id="CUR-202",
        customer_id="CUST-1",
        initial_balance=Money("2500.00", "INR"),
        overdraft_limit=Money("15000.00", "INR")
    )
    account_repo.save(curr)

    # 4. Query by customer_id
    cust_accounts = account_repo.get_by_customer_id("CUST-1")
    assert len(cust_accounts) == 2

    # 5. Update account status & balance
    loaded_sav.freeze()
    account_repo.update(loaded_sav)

    refreshed_sav = account_repo.get_by_id("SAV-101")
    assert refreshed_sav.status == AccountStatus.FROZEN


@pytest.mark.parametrize("repo_type", ["in_memory", "sqlite"])
def test_transaction_repository(repo_type):
    if repo_type == "in_memory":
        tx_repo = InMemoryTransactionRepository()
    else:
        tx_repo = SQLiteRepository(":memory:")

    tx1 = Transaction.create(
        account_id="ACC-001",
        transaction_type=TransactionType.DEPOSIT,
        amount=Money("1000.00", "INR"),
        status=TransactionStatus.COMPLETED,
        reference_id="REF-123",
        description="Salary Deposit"
    )
    tx2 = Transaction.create(
        account_id="ACC-001",
        transaction_type=TransactionType.WITHDRAWAL,
        amount=Money("200.00", "INR"),
        status=TransactionStatus.COMPLETED,
        reference_id="REF-124",
        description="ATM Cash"
    )

    if repo_type == "sqlite":
        tx_repo.save_tx(tx1)
        tx_repo.save_tx(tx2)
    else:
        tx_repo.save(tx1)
        tx_repo.save(tx2)

    # Query by account_id
    history = tx_repo.get_by_account_id("ACC-001")
    assert len(history) == 2
    assert history[0].amount == Money("1000.00", "INR")
    assert history[1].amount == Money("200.00", "INR")

    # Query by reference_id
    ref_matches = tx_repo.get_by_reference_id("REF-123")
    assert len(ref_matches) == 1
    assert ref_matches[0].transaction_id == tx1.transaction_id
