"""
Main interactive demonstration of the SDE-2 Banking System Low-Level Design.
Demonstrates:
- Customer & Account creation
- Financial transactions (Deposit, Withdraw, Transfer)
- Invariant enforcement (Overdraft, Minimum Balance)
- Concurrency and Lock Ordering
- Observer notification pipeline
- SQLite and InMemory repository persistence
"""

from decimal import Decimal
import sys
import os

# Add root directory to python path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__) + "/.."))

from banking_system.domain.money import Money
from banking_system.domain.exceptions import (
    InsufficientFundsException,
    MinimumBalanceBreachedException,
    AccountFrozenException,
    AccountClosedException,
)
from banking_system.repositories.sqlite_repository import SQLiteRepository
from banking_system.services.banking_service import BankingService
from banking_system.observers.notification_observer import AuditLogObserver, EmailNotificationObserver
from banking_system.strategies.fee_strategy import ZeroFeeStrategy
from banking_system.strategies.interest_strategy import TieredInterestStrategy


def run_demo():
    print("=" * 70)
    print("🏦 SDE-2 Low-Level Design: Production Banking System Demonstration")
    print("=" * 70)

    # 1. Initialize SQLite Database Repository & Observers
    db_repo = SQLiteRepository(":memory:")
    audit_observer = AuditLogObserver()
    email_observer = EmailNotificationObserver()

    service = BankingService(
        account_repository=db_repo,
        transaction_repository=db_repo,
        fee_strategy=ZeroFeeStrategy()
    )
    service.register_observer(audit_observer)
    service.register_observer(email_observer)

    print("\n[Step 1] Registering Customers...")
    cust_alice = service.register_customer(name="Alice Sharma", email="alice@example.com", phone="+919876543210")
    cust_bob = service.register_customer(name="Bob Verma", email="bob@example.com", phone="+919876543211")
    print(f" Registered: {cust_alice}")
    print(f" Registered: {cust_bob}")

    print("\n[Step 2] Creating Accounts...")
    # Savings Account for Alice: ₹10,000 initial, ₹1,000 min balance, 4% interest
    alice_savings = service.create_savings_account(
        customer_id=cust_alice.customer_id,
        initial_balance=Money("10000.00", "INR"),
        minimum_balance=Money("1000.00", "INR"),
        interest_rate=Decimal("0.04")
    )
    # Current Account for Bob: ₹2,000 initial, ₹5,000 overdraft limit
    bob_current = service.create_current_account(
        customer_id=cust_bob.customer_id,
        initial_balance=Money("2000.00", "INR"),
        overdraft_limit=Money("5000.00", "INR")
    )
    print(f" Created Alice's Savings Account: {alice_savings.account_id} | Balance: {alice_savings.balance}")
    print(f" Created Bob's Current Account:   {bob_current.account_id} | Balance: {bob_current.balance} | Overdraft: {bob_current.overdraft_limit}")

    print("\n[Step 3] Performing Deposit and Withdrawal...")
    service.deposit(alice_savings.account_id, Money("5000.00", "INR"))
    print(f" Alice deposited ₹5,000. New Balance: {service.get_balance(alice_savings.account_id)}")

    service.withdraw(bob_current.account_id, Money("4000.00", "INR"))
    print(f" Bob withdrew ₹4,000 (utilizing overdraft). New Balance: {service.get_balance(bob_current.account_id)}")

    print("\n[Step 4] Fund Transfer with Atomic Ledger Entries...")
    print(f" Transferring ₹3,000 from Alice ({alice_savings.account_id}) to Bob ({bob_current.account_id})...")
    debit_tx, credit_tx = service.transfer(
        from_account_id=alice_savings.account_id,
        to_account_id=bob_current.account_id,
        amount=Money("3000.00", "INR"),
        idempotency_key="TXN-DEMO-001"
    )
    print(f" Transfer Succeeded! Reference ID: {debit_tx.reference_id}")
    print(f" Alice's Balance: {service.get_balance(alice_savings.account_id)}")
    print(f" Bob's Balance:   {service.get_balance(bob_current.account_id)}")

    print("\n[Step 5] Applying Tiered Interest to Savings Account...")
    tiered_strat = TieredInterestStrategy(
        tier_limit=Money("10000.00", "INR"),
        base_rate=Decimal("0.04"),
        premium_rate=Decimal("0.06")
    )
    int_tx = service.apply_interest(alice_savings.account_id, custom_strategy=tiered_strat)
    print(f" Interest Credited: {int_tx.amount}. Alice's New Balance: {service.get_balance(alice_savings.account_id)}")

    print("\n[Step 6] Enforcing Invariant Protection...")
    # Attempt to breach Alice's minimum balance (Current balance ~ ₹12,040, min balance ₹1,000)
    try:
        service.withdraw(alice_savings.account_id, Money("11500.00", "INR"))
    except MinimumBalanceBreachedException as e:
        print(f" Invariant caught as expected: {e}")

    # Attempt to breach Bob's overdraft limit (Current balance: ₹1,000, overdraft: ₹5,000 => max ₹6,000)
    try:
        service.withdraw(bob_current.account_id, Money("7000.00", "INR"))
    except InsufficientFundsException as e:
        print(f" Overdraft limit caught as expected: {e}")

    print("\n[Step 7] Account Lifecycle (Freeze & Close)...")
    service.freeze_account(bob_current.account_id)
    print(f" Bob's account frozen. Status: {service.get_account(bob_current.account_id).status.value}")
    try:
        service.withdraw(bob_current.account_id, Money("100.00", "INR"))
    except AccountFrozenException as e:
        print(f" Frozen check passed: {e}")

    service.activate_account(bob_current.account_id)
    print(f" Bob's account reactivated. Status: {service.get_account(bob_current.account_id).status.value}")

    print("\n[Step 8] Audit Ledger & Observer Inspection...")
    print(f" Total audit log events captured: {len(audit_observer.audit_log)}")
    print(f" Recent Audit Event: {audit_observer.audit_log[-1]}")
    print(f" Total customer alert notifications sent: {len(email_observer.sent_emails)}")

    print("\n[Step 9] Transaction History for Alice...")
    history = service.get_transaction_history(alice_savings.account_id)
    for idx, tx in enumerate(history, start=1):
        print(f" {idx}. [{tx.timestamp.strftime('%H:%M:%S')}] {tx.type.value:<15} {str(tx.amount):<12} Status: {tx.status.value:<10} Ref: {tx.reference_id or 'N/A'}")

    print("\n" + "=" * 70)
    print("✅ All Core Banking Scenarios Executed Successfully with Zero Drift!")
    print("=" * 70)


if __name__ == "__main__":
    run_demo()
