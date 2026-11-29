"""
Concurrency and Thread-Safety stress tests for Account withdrawals and bidirectional transfers.
Verifies prevention of race conditions, double-spending, and deadlocks.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import pytest

from banking_system.domain.money import Money
from banking_system.domain.exceptions import BankingException
from banking_system.repositories.in_memory_repository import (
    InMemoryAccountRepository,
    InMemoryTransactionRepository,
)
from banking_system.services.banking_service import BankingService


def test_concurrent_withdrawal_prevents_double_spending():
    """
    Scenario:
    - Account Balance: ₹1,000 (Savings account with min balance ₹0).
    - Request 1: Withdraw ₹800.
    - Request 2: Withdraw ₹800.
    - Expected outcome: Exactly ONE withdrawal succeeds, ONE fails with InsufficientFunds.
      Final balance must be ₹200.00.
    """
    acc_repo = InMemoryAccountRepository()
    tx_repo = InMemoryTransactionRepository()
    service = BankingService(account_repository=acc_repo, transaction_repository=tx_repo)

    cust = service.register_customer(name="Concurrent User", email="concurrent@example.com")
    sav = service.create_savings_account(
        customer_id=cust.customer_id,
        initial_balance=Money("1000.00", "INR"),
        minimum_balance=Money("0.00", "INR")
    )

    success_count = 0
    failure_count = 0
    errors = []

    def attempt_withdraw():
        try:
            service.withdraw(sav.account_id, Money("800.00", "INR"))
            return True, None
        except Exception as e:
            return False, e

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(attempt_withdraw) for _ in range(2)]
        for f in as_completed(futures):
            ok, err = f.result()
            if ok:
                success_count += 1
            else:
                failure_count += 1
                errors.append(err)

    assert success_count == 1, f"Expected exactly 1 withdrawal to succeed, got {success_count}"
    assert failure_count == 1, f"Expected exactly 1 withdrawal to fail, got {failure_count}"
    assert service.get_balance(sav.account_id) == Money("200.00", "INR")


def test_high_concurrency_stress_withdrawals():
    """
    Stress scenario:
    - Balance: ₹1,000, Minimum balance: ₹500.
    - 20 concurrent threads attempt to withdraw ₹100 each (total attempt ₹2,000).
    - Only 5 withdrawals should succeed (5 * 100 = 500 deducted, remaining 500).
    - Exactly 15 withdrawals must fail.
    - Final balance must be exactly ₹500.00.
    """
    acc_repo = InMemoryAccountRepository()
    tx_repo = InMemoryTransactionRepository()
    service = BankingService(account_repository=acc_repo, transaction_repository=tx_repo)

    cust = service.register_customer(name="Stress Tester", email="stress@example.com")
    sav = service.create_savings_account(
        customer_id=cust.customer_id,
        initial_balance=Money("1000.00", "INR"),
        minimum_balance=Money("500.00", "INR")
    )

    success_count = 0
    failure_count = 0

    def withdraw_slice():
        try:
            service.withdraw(sav.account_id, Money("100.00", "INR"))
            return True
        except BankingException:
            return False

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(withdraw_slice) for _ in range(20)]
        for f in as_completed(futures):
            if f.result():
                success_count += 1
            else:
                failure_count += 1

    assert success_count == 5
    assert failure_count == 15
    assert service.get_balance(sav.account_id) == Money("500.00", "INR")


def test_concurrent_bidirectional_transfers_no_deadlock():
    """
    Cross-transfer scenario:
    - Thread 1 repeatedly transfers A -> B
    - Thread 2 repeatedly transfers B -> A
    - Without global lock ordering, this pattern causes circular wait deadlocks.
    - With our min(account_id) lock ordering, execution completes cleanly without deadlock.
    """
    acc_repo = InMemoryAccountRepository()
    tx_repo = InMemoryTransactionRepository()
    service = BankingService(account_repository=acc_repo, transaction_repository=tx_repo)

    cust = service.register_customer(name="Trader", email="trader@example.com")
    acc_a = service.create_current_account(customer_id=cust.customer_id, initial_balance=Money("10000.00", "INR"))
    acc_b = service.create_current_account(customer_id=cust.customer_id, initial_balance=Money("10000.00", "INR"))

    iterations = 25

    def transfer_a_to_b():
        for _ in range(iterations):
            try:
                service.transfer(acc_a.account_id, acc_b.account_id, Money("10.00", "INR"))
            except Exception:
                pass

    def transfer_b_to_a():
        for _ in range(iterations):
            try:
                service.transfer(acc_b.account_id, acc_a.account_id, Money("10.00", "INR"))
            except Exception:
                pass

    t1 = threading.Thread(target=transfer_a_to_b)
    t2 = threading.Thread(target=transfer_b_to_a)

    t1.start()
    t2.start()

    # Wait for completion (with timeout to verify no hanging deadlock)
    t1.join(timeout=5)
    t2.join(timeout=5)

    assert not t1.is_alive(), "Thread 1 deadlocked!"
    assert not t2.is_alive(), "Thread 2 deadlocked!"

    # Total money in system must remain invariant: 10,000 + 10,000 = 20,000 INR
    total = service.get_balance(acc_a.account_id) + service.get_balance(acc_b.account_id)
    assert total == Money("20000.00", "INR")
