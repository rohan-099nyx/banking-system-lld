"""
Unit tests for Deposit operations, validations, and lifecycle restrictions.
"""

import pytest
from banking_system.domain.money import Money
from banking_system.domain.savings_account import SavingsAccount
from banking_system.domain.exceptions import (
    InvalidAmountException,
    AccountFrozenException,
    AccountClosedException,
)
from banking_system.repositories.in_memory_repository import (
    InMemoryAccountRepository,
    InMemoryTransactionRepository,
)
from banking_system.services.banking_service import BankingService


@pytest.fixture
def banking_setup():
    acc_repo = InMemoryAccountRepository()
    tx_repo = InMemoryTransactionRepository()
    service = BankingService(account_repository=acc_repo, transaction_repository=tx_repo)
    cust = service.register_customer(name="Rohan", email="rohan@example.com")
    savings = service.create_savings_account(
        customer_id=cust.customer_id,
        initial_balance=Money("2000.00", "INR"),
        minimum_balance=Money("500.00", "INR")
    )
    return service, savings


def test_valid_deposit(banking_setup):
    service, account = banking_setup
    tx = service.deposit(account.account_id, Money("1500.00", "INR"))
    
    assert tx.status.value == "COMPLETED"
    assert tx.amount == Money("1500.00", "INR")
    assert service.get_balance(account.account_id) == Money("3500.00", "INR")


def test_deposit_negative_or_zero_amount(banking_setup):
    service, account = banking_setup
    
    with pytest.raises(InvalidAmountException):
        service.deposit(account.account_id, Money("-500.00", "INR"))

    with pytest.raises(InvalidAmountException):
        service.deposit(account.account_id, Money("0.00", "INR"))


def test_deposit_to_frozen_account(banking_setup):
    service, account = banking_setup
    service.freeze_account(account.account_id)

    with pytest.raises(AccountFrozenException):
        service.deposit(account.account_id, Money("500.00", "INR"))


def test_deposit_to_closed_account(banking_setup):
    service, account = banking_setup
    service.close_account(account.account_id)

    with pytest.raises(AccountClosedException):
        service.deposit(account.account_id, Money("500.00", "INR"))
