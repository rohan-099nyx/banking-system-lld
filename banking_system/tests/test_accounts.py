"""
Unit tests for Money Value Object, Customer Entity, and Account Lifecycle.
"""

from decimal import Decimal
import pytest

from banking_system.domain.money import Money
from banking_system.domain.customer import Customer
from banking_system.domain.savings_account import SavingsAccount
from banking_system.domain.current_account import CurrentAccount
from banking_system.domain.account import AccountStatus
from banking_system.domain.exceptions import (
    CurrencyMismatchException,
    InvalidAmountException,
    InvalidAccountStateException,
    MinimumBalanceBreachedException,
)


def test_money_immutability_and_precision():
    m1 = Money("100.50", "INR")
    m2 = Money("50.25", "INR")
    
    assert m1.amount == Decimal("100.50")
    assert m1.currency == "INR"
    assert (m1 + m2) == Money("150.75", "INR")
    assert (m1 - m2) == Money("50.25", "INR")
    assert (m2 * 2) == Money("100.50", "INR")

    # Prohibit floating-point initialization
    with pytest.raises(TypeError, match="Floating-point numbers are prohibited"):
        Money(100.50, "INR")

    # Immutability check
    with pytest.raises(AttributeError):
        m1.amount = Decimal("200.00")  # type: ignore


def test_money_currency_mismatch():
    m_inr = Money("100.00", "INR")
    m_usd = Money("100.00", "USD")

    with pytest.raises(CurrencyMismatchException):
        _ = m_inr + m_usd

    with pytest.raises(CurrencyMismatchException):
        _ = m_inr < m_usd


def test_customer_validation():
    cust = Customer(customer_id="C001", name="Dev Sharma", email="dev@test.com", phone="1234567890")
    assert cust.customer_id == "C001"
    assert cust.name == "Dev Sharma"
    assert cust.email == "dev@test.com"

    with pytest.raises(ValueError, match="Invalid email"):
        Customer(customer_id="C002", name="Bad Email", email="not-an-email")

    with pytest.raises(ValueError, match="Customer ID cannot be empty"):
        Customer(customer_id="", name="Valid", email="valid@test.com")


def test_account_encapsulation_balance_read_only():
    acc = SavingsAccount(
        account_id="SAV-1",
        customer_id="C001",
        initial_balance=Money("1000.00", "INR")
    )
    # Direct balance assignment must fail
    with pytest.raises(AttributeError):
        acc.balance = Money("9999.00", "INR")  # type: ignore


def test_savings_account_minimum_balance():
    # Attempting to initialize below minimum balance must fail
    with pytest.raises(MinimumBalanceBreachedException):
        SavingsAccount(
            account_id="SAV-BAD",
            customer_id="C001",
            initial_balance=Money("200.00", "INR"),
            minimum_balance=Money("500.00", "INR")
        )


def test_account_lifecycle_transitions():
    acc = SavingsAccount(
        account_id="SAV-LIFE",
        customer_id="C001",
        initial_balance=Money("1000.00", "INR")
    )
    assert acc.status == AccountStatus.ACTIVE

    # ACTIVE -> FROZEN
    acc.freeze()
    assert acc.status == AccountStatus.FROZEN

    # FROZEN -> ACTIVE
    acc.activate()
    assert acc.status == AccountStatus.ACTIVE

    # ACTIVE -> CLOSED
    acc.close()
    assert acc.status == AccountStatus.CLOSED

    # CLOSED is terminal: cannot freeze or activate
    with pytest.raises(InvalidAccountStateException):
        acc.freeze()

    with pytest.raises(InvalidAccountStateException):
        acc.activate()

    with pytest.raises(InvalidAccountStateException):
        acc.close()
