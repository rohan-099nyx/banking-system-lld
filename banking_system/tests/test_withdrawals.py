"""
Unit tests for Withdrawal operations across Savings and Current accounts.
"""

import pytest
from banking_system.domain.money import Money
from banking_system.domain.exceptions import (
    InvalidAmountException,
    InsufficientFundsException,
    MinimumBalanceBreachedException,
    AccountFrozenException,
    AccountClosedException,
)
from banking_system.repositories.in_memory_repository import (
    InMemoryAccountRepository,
    InMemoryTransactionRepository,
)
from banking_system.services.banking_service import BankingService


@pytest.fixture
def banking_service():
    acc_repo = InMemoryAccountRepository()
    tx_repo = InMemoryTransactionRepository()
    return BankingService(account_repository=acc_repo, transaction_repository=tx_repo)


def test_savings_account_withdrawal(banking_service):
    cust = banking_service.register_customer(name="Pooja", email="pooja@example.com")
    # Balance: 5000, Min Balance: 1000
    sav = banking_service.create_savings_account(
        customer_id=cust.customer_id,
        initial_balance=Money("5000.00", "INR"),
        minimum_balance=Money("1000.00", "INR")
    )

    # Valid withdrawal
    tx = banking_service.withdraw(sav.account_id, Money("2000.00", "INR"))
    assert tx.status.value == "COMPLETED"
    assert banking_service.get_balance(sav.account_id) == Money("3000.00", "INR")

    # Withdrawal violating minimum balance (remaining would be 500 < 1000)
    with pytest.raises(MinimumBalanceBreachedException):
        banking_service.withdraw(sav.account_id, Money("2500.00", "INR"))


def test_current_account_overdraft_withdrawal(banking_service):
    cust = banking_service.register_customer(name="Vikram", email="vikram@example.com")
    # Balance: 1000, Overdraft: 5000 (total available: 6000)
    curr = banking_service.create_current_account(
        customer_id=cust.customer_id,
        initial_balance=Money("1000.00", "INR"),
        overdraft_limit=Money("5000.00", "INR")
    )

    # Withdraw into overdraft
    tx = banking_service.withdraw(curr.account_id, Money("3000.00", "INR"))
    assert tx.status.value == "COMPLETED"
    assert banking_service.get_balance(curr.account_id) == Money("-2000.00", "INR")

    # Further withdrawal within remaining overdraft (3000 left)
    banking_service.withdraw(curr.account_id, Money("2500.00", "INR"))
    assert banking_service.get_balance(curr.account_id) == Money("-4500.00", "INR")

    # Exceeding total overdraft
    with pytest.raises(InsufficientFundsException):
        banking_service.withdraw(curr.account_id, Money("1000.00", "INR"))


def test_withdraw_invalid_amount(banking_service):
    cust = banking_service.register_customer(name="Anil", email="anil@example.com")
    curr = banking_service.create_current_account(customer_id=cust.customer_id)

    with pytest.raises(InvalidAmountException):
        banking_service.withdraw(curr.account_id, Money("-100.00", "INR"))

    with pytest.raises(InvalidAmountException):
        banking_service.withdraw(curr.account_id, Money("0.00", "INR"))


def test_withdraw_frozen_and_closed(banking_service):
    cust = banking_service.register_customer(name="Kavita", email="kavita@example.com")
    sav = banking_service.create_savings_account(
        customer_id=cust.customer_id,
        initial_balance=Money("3000.00", "INR"),
        minimum_balance=Money("500.00", "INR")
    )

    banking_service.freeze_account(sav.account_id)
    with pytest.raises(AccountFrozenException):
        banking_service.withdraw(sav.account_id, Money("100.00", "INR"))

    banking_service.activate_account(sav.account_id)
    banking_service.close_account(sav.account_id)
    with pytest.raises(AccountClosedException):
        banking_service.withdraw(sav.account_id, Money("100.00", "INR"))
