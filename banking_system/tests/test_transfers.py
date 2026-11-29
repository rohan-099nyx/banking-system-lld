"""
Unit and integration tests for Transfer operations, Atomicity, Rollback, and Idempotency.
"""

import pytest
from banking_system.domain.money import Money
from banking_system.domain.exceptions import (
    InvalidAmountException,
    DuplicateTransactionException,
    TransferFailedException,
    AccountFrozenException,
    InsufficientFundsException,
)
from banking_system.repositories.in_memory_repository import (
    InMemoryAccountRepository,
    InMemoryTransactionRepository,
)
from banking_system.services.banking_service import BankingService


@pytest.fixture
def transfer_setup():
    acc_repo = InMemoryAccountRepository()
    tx_repo = InMemoryTransactionRepository()
    service = BankingService(account_repository=acc_repo, transaction_repository=tx_repo)

    cust1 = service.register_customer(name="Sender", email="sender@example.com")
    cust2 = service.register_customer(name="Receiver", email="receiver@example.com")

    # Sender: 10,000 INR
    acc1 = service.create_savings_account(
        customer_id=cust1.customer_id,
        initial_balance=Money("10000.00", "INR"),
        minimum_balance=Money("500.00", "INR")
    )
    # Receiver: 2,000 INR
    acc2 = service.create_savings_account(
        customer_id=cust2.customer_id,
        initial_balance=Money("2000.00", "INR"),
        minimum_balance=Money("500.00", "INR")
    )
    return service, acc1, acc2


def test_successful_transfer(transfer_setup):
    service, acc1, acc2 = transfer_setup

    debit_tx, credit_tx = service.transfer(
        from_account_id=acc1.account_id,
        to_account_id=acc2.account_id,
        amount=Money("3000.00", "INR"),
        idempotency_key="TRF-UNIQUE-001"
    )

    assert service.get_balance(acc1.account_id) == Money("7000.00", "INR")
    assert service.get_balance(acc2.account_id) == Money("5000.00", "INR")
    assert debit_tx.reference_id == "TRF-UNIQUE-001"
    assert credit_tx.reference_id == "TRF-UNIQUE-001"
    assert debit_tx.type.value == "TRANSFER_DEBIT"
    assert credit_tx.type.value == "TRANSFER_CREDIT"


def test_transfer_to_same_account(transfer_setup):
    service, acc1, _ = transfer_setup

    with pytest.raises(InvalidAmountException, match="Source and destination accounts cannot be identical"):
        service.transfer(acc1.account_id, acc1.account_id, Money("100.00", "INR"))


def test_transfer_insufficient_funds(transfer_setup):
    service, acc1, acc2 = transfer_setup

    with pytest.raises(Exception):
        # Breaches sender's balance
        service.transfer(acc1.account_id, acc2.account_id, Money("10000.00", "INR"))

    # Verify no funds deducted
    assert service.get_balance(acc1.account_id) == Money("10000.00", "INR")
    assert service.get_balance(acc2.account_id) == Money("2000.00", "INR")


def test_transfer_atomic_rollback_on_destination_failure(transfer_setup):
    service, acc1, acc2 = transfer_setup

    # Freeze destination account
    service.freeze_account(acc2.account_id)

    # Transfer should fail at credit phase and trigger immediate rollback
    with pytest.raises(TransferFailedException):
        service.transfer(acc1.account_id, acc2.account_id, Money("1000.00", "INR"))

    # Invariant: Sender's balance MUST remain 10,000 (No money vanished or leaked!)
    assert service.get_balance(acc1.account_id) == Money("10000.00", "INR")
    assert service.get_balance(acc2.account_id) == Money("2000.00", "INR")


def test_transfer_idempotency_key(transfer_setup):
    service, acc1, acc2 = transfer_setup

    key = "IDEMP-KEY-999"
    service.transfer(acc1.account_id, acc2.account_id, Money("1000.00", "INR"), idempotency_key=key)

    # Repeating with the exact same idempotency key must be rejected
    with pytest.raises(DuplicateTransactionException):
        service.transfer(acc1.account_id, acc2.account_id, Money("1000.00", "INR"), idempotency_key=key)

    # Invariant: only 1 transfer succeeded
    assert service.get_balance(acc1.account_id) == Money("9000.00", "INR")
    assert service.get_balance(acc2.account_id) == Money("3000.00", "INR")
