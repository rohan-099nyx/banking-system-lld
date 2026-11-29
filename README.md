# 🏦 Production-Grade Banking System — SDE-2 Low-Level Design (LLD) in Python

[![Tests](https://img.shields.io/badge/pytest-26%20passed-brightgreen.svg)](#)
[![Python](https://img.shields.io/badge/python-3.14-blue.svg)](#)
[![Architecture](https://img.shields.io/badge/design-SOLID%20%7C%20OOP-purple.svg)](#)
[![Frontend](https://img.shields.io/badge/frontend-Tailwind%20%7C%20Mermaid-teal.svg)](#)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](#)

> Complete reference implementation and Low-Level Design (LLD) for a production-oriented Banking System in Python. Built for SDE-2 interviews, featuring thread-safe concurrency control, deadlock-free lock ordering, strict balance encapsulation, Decimal precision, repository abstractions (SQLite + In-Memory), and an interactive web frontend.

---

## 🌐 Live Website Frontend
Open `index.html` in your web browser or view via GitHub Pages to access:
- **Interactive Banking Dashboard**: Live account balances, real-time deposits, withdrawals, and invariant checks.
- **Atomic Fund Transfer Simulator**: Experience deadlock-free lock ordering and all-or-nothing rollback mechanisms.
- **Concurrency & Race Condition Lab**: Visual simulation of simultaneous withdrawals preventing double-spending.
- **Interactive UML Diagrams**: Mermaid-rendered Class Diagram, Account Lifecycle State Machine, and Sequence Diagram.
- **25 SDE-2 Interview Answers**: Searchable accordion covering Python internals, OOP, SOLID principles, concurrency, and architecture defenses.

```bash
# Launch a local server to view the frontend:
python -m http.server 8000
# Then visit: http://localhost:8000
```

---

## 🚀 Running Tests & Verification

```bash
# Run the complete test suite (26 tests, 100% pass):
pytest banking_system/tests -v

# Run the CLI demonstration:
python -m banking_system.main
```

---

# December 1: OOP & Banking System — SDE-2 Low-Level Design (LLD) Reference Manual

This document provides the SDE-2 architectural defense, design diagrams, SOLID principle analysis, and complete answers to the 25 interview questions for the production-oriented Banking System implemented in Python.

---

## 1. System Architecture & UML Diagrams

### A. Class Diagram
```mermaid
classDiagram
    direction TB

    class Money {
        -Decimal _amount
        -str _currency
        +amount : Decimal
        +currency : str
        +is_positive() bool
        +is_negative() bool
        +__add__(Money) Money
        +__sub__(Money) Money
        +__mul__(factor) Money
    }

    class AccountStatus {
        <<enumeration>>
        ACTIVE
        FROZEN
        CLOSED
    }

    class TransactionType {
        <<enumeration>>
        DEPOSIT
        WITHDRAWAL
        TRANSFER_DEBIT
        TRANSFER_CREDIT
        INTEREST
        FEE
    }

    class TransactionStatus {
        <<enumeration>>
        PENDING
        COMPLETED
        FAILED
        REVERSED
    }

    class Customer {
        -str _customer_id
        -str _name
        -str _email
        -str _phone
        -datetime _created_at
        +update_contact_info(email, phone)
    }

    class Account {
        <<abstract>>
        #str _account_id
        #str _customer_id
        #Money _balance
        #str _currency
        #AccountStatus _status
        #RLock _lock
        +balance : Money
        +status : AccountStatus
        +deposit(amount, ref, desc) Transaction
        +withdraw(amount, ref, desc) Transaction
        +freeze()
        +activate()
        +close()
        #_validate_withdrawal_invariants(amount)*
        +get_account_type()* str
    }

    class SavingsAccount {
        -Money _minimum_balance
        -Decimal _interest_rate
        +minimum_balance : Money
        +interest_rate : Decimal
        #_validate_withdrawal_invariants(amount)
        +get_account_type() str
    }

    class CurrentAccount {
        -Money _overdraft_limit
        +overdraft_limit : Money
        #_validate_withdrawal_invariants(amount)
        +get_account_type() str
    }

    class Transaction {
        +str transaction_id
        +str account_id
        +TransactionType type
        +Money amount
        +datetime timestamp
        +TransactionStatus status
        +str reference_id
        +str description
        +str failure_reason
    }

    class AccountRepository {
        <<interface>>
        +save(account)*
        +get_by_id(account_id)* Account
        +get_by_customer_id(customer_id)* List
        +update(account)*
        +all()* List
    }

    class TransactionRepository {
        <<interface>>
        +save(transaction)*
        +get_by_id(transaction_id)* Transaction
        +get_by_account_id(account_id)* List
        +get_by_reference_id(reference_id)* List
    }

    class SQLiteRepository {
        -Connection _conn
        -Lock _lock
    }

    class InMemoryAccountRepository {
        -dict _accounts
        -Lock _lock
    }

    class InterestStrategy {
        <<interface>>
        +calculate_interest(balance)* Money
    }

    class FeeStrategy {
        <<interface>>
        +calculate_fee(amount, current_balance)* Money
    }

    class TransferService {
        -AccountRepository _account_repo
        -TransactionRepository _tx_repo
        -NotificationSubject _notification_subject
        +transfer(from_id, to_id, amount, idempotency_key) Tuple
    }

    class BankingService {
        -AccountRepository _account_repo
        -TransactionRepository _tx_repo
        -AccountService _account_service
        -TransferService _transfer_service
        -InterestService _interest_service
        +register_customer() Customer
        +create_savings_account() SavingsAccount
        +create_current_account() CurrentAccount
        +deposit() Transaction
        +withdraw() Transaction
        +transfer() Tuple
        +apply_interest() Transaction
    }

    Account <|-- SavingsAccount : Inheritance
    Account <|-- CurrentAccount : Inheritance
    Account o-- Money : Holds
    Account --> AccountStatus : Has State
    Customer "1" -- "*" Account : Owns
    AccountRepository <|.. InMemoryAccountRepository : Implements
    AccountRepository <|.. SQLiteRepository : Implements
    TransactionRepository <|.. SQLiteRepository : Implements
    BankingService --> TransferService : Delegates
    BankingService --> AccountRepository : DIP
    BankingService --> TransactionRepository : DIP
    BankingService --> FeeStrategy : Strategy Pattern
    TransferService --> Transaction : Generates Ledger
    Transaction --> TransactionType : Has Type
    Transaction --> TransactionStatus : Has Status
    Transaction o-- Money : Holds Amount
```

---

### B. Account Lifecycle State Machine
```mermaid
stateDiagram-v2
    [*] --> ACTIVE : Account Opened
    ACTIVE --> FROZEN : Suspicious Activity / Admin Freeze
    FROZEN --> ACTIVE : Verification Completed (Activate)
    ACTIVE --> CLOSED : Customer Closes Account
    FROZEN --> CLOSED : Compliance Termination
    CLOSED --> [*] : Terminal State (Cannot Reopen)
```

---

### C. Atomic Transfer Sequence with Lock Ordering
```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant Service as TransferService
    participant AccA as Account A (SAV-1)
    participant AccB as Account B (CUR-2)
    participant Repo as AccountRepository
    participant TxRepo as TransactionRepository
    participant Sub as NotificationSubject

    Client->>Service: transfer(from="SAV-1", to="CUR-2", amount=₹3000, key="TX-99")
    Note over Service: 1. Idempotency Check via TxRepo
    Note over Service: 2. Lock Ordering: acquire min("CUR-2", "SAV-1") -> AccB then AccA
    Service->>AccB: acquire lock
    Service->>AccA: acquire lock
    
    rect rgb(240, 248, 255)
        Note over Service, AccA: Step 3: Debit Source Account
        Service->>AccA: withdraw(₹3000)
        AccA-->>Service: debit_tx (COMPLETED)
    end

    rect rgb(255, 250, 240)
        Note over Service, AccB: Step 4: Credit Destination Account
        alt Credit Succeeds
            Service->>AccB: deposit(₹3000)
            AccB-->>Service: credit_tx (COMPLETED)
            Service->>Repo: update(AccA), update(AccB)
            Service->>TxRepo: save(TRANSFER_DEBIT), save(TRANSFER_CREDIT)
            Service->>Sub: notify_completed(tx)
            Service-->>Client: (debit_tx, credit_tx)
        else Credit Fails (e.g. AccB is Frozen)
            Service->>AccA: deposit(₹3000) [ROLLBACK DEBIT]
            Service->>Repo: update(AccA)
            Service->>TxRepo: save(TRANSFER_CREDIT [FAILED])
            Service->>Sub: notify_failed(failed_tx)
            Service-->>Client: TransferFailedException (No money lost)
        end
    end

    Service->>AccA: release lock
    Service->>AccB: release lock
```

---

## 2. SOLID Principles In The Banking Implementation

| Principle | Where Applied in the Codebase | Architectural Rationale |
|---|---|---|
| **SRP (Single Responsibility)** | `Account` manages balance and invariant state. `TransferService` handles multi-account transfer coordination. `SQLiteRepository` handles SQL serialization. `NotificationSubject` handles broadcasting. | Changes to persistence schema or notification channels don't touch financial balance validation logic. |
| **OCP (Open-Closed Principle)** | New account types (e.g. `FixedDepositAccount`) inherit from `Account` and implement `_validate_withdrawal_invariants()` without editing existing withdrawal workflows. `InterestStrategy` and `FeeStrategy` allow new calculation algorithms via plug-in classes. | Adding new account rules does not require modifying tested base code. |
| **LSP (Liskov Substitution)** | Both `SavingsAccount` and `CurrentAccount` can be passed anywhere an `Account` is expected. Neither weakens preconditions or violates postconditions; both honor the `balance: Money` contract. | Polymorphic handlers in `TransferService` treat any two `Account` instances identically without `isinstance()` branching. |
| **ISP (Interface Segregation)** | Persistence is split into `AccountRepository` and `TransactionRepository` rather than a monolithic `BankingDatabaseInterface`. Observers only implement `TransactionObserver`. | Read/write clients of the ledger aren't forced to depend on account entity mutations. |
| **DIP (Dependency Inversion)** | `BankingService`, `TransferService`, and `InterestService` depend on abstract interfaces (`AccountRepository`, `TransactionRepository`), not on `sqlite3` or memory tables. | Seamless switching between `InMemoryRepository` for ultra-fast unit testing and `SQLiteRepository` or PostgreSQL for production. |

---

## 3. Defense of 25 SDE-2 Low-Level Design Interview Questions

### Group A: OOP & Python Internals

#### 1. Explain polymorphism with a real-world example.
**Answer:** Polymorphism allows objects of different types to respond to the same interface with type-specific behaviors. In our banking system, `Account.withdraw(amount)` is polymorphic. When `withdraw(₹1,000)` is invoked on a `SavingsAccount`, it checks the minimum balance requirement (e.g. ₹500 floor). When invoked on a `CurrentAccount`, it permits negative balances down to the overdraft limit (e.g. -₹10,000). The calling service executes `account.withdraw(amount)` uniformly without knowing whether it is dealing with savings or current.

#### 2. When would you choose composition over inheritance?
**Answer:** Use inheritance only for strict "is-a" structural relationships where the subtype fully preserves the contract of the supertype (LSP). Use composition for "has-a" or behavior-swapping capabilities. In our banking system, `SavingsAccount` inherits from `Account` because it is genuinely an account with state, identity, and balance. However, **interest calculation** uses composition via `InterestStrategy`. If we had hard-coded interest calculation into `SavingsAccount`, we couldn't dynamically switch from Simple Interest to Tiered Interest without subclass explosion.

#### 3. What is the difference between an abstract class and a Protocol in Python?
**Answer:** An Abstract Base Class (`abc.ABC`) enforces **nominal subtyping** at runtime; subclasses must explicitly inherit from it or register, and un-instantiated abstract methods raise `TypeError` at construction time. A `typing.Protocol` enforces **structural subtyping (duck typing)** statically via `mypy`. A class matches a Protocol simply by having matching method signatures, without inheriting from it. For core domain models where identity and shared behavior (`_lock`, `_balance`, lifecycle) exist, an ABC is preferred. For lightweight observer contracts, a Protocol or ABC works well.

#### 4. Explain Python Method Resolution Order (MRO).
**Answer:** Python uses the **C3 Linearization Algorithm** to determine the lookup order for methods and attributes in inheritance hierarchies (especially multiple inheritance). It guarantees two properties: (1) children precede parents, and (2) order of parents in declaration is preserved. In Python, you can inspect it via `Class.__mro__`. Using `super().method()` invokes the next class in the C3 MRO chain, not necessarily the immediate syntactic parent.

#### 5. How does encapsulation work in Python?
**Answer:** Python does not enforce private access modifiers at the compiler level. Instead, it relies on naming conventions and language features:
1. `_single_leading_underscore`: Signals protected/internal attribute by convention.
2. `__double_leading_underscore`: Triggers name mangling (`_ClassName__attribute`) to prevent accidental collision in subclasses.
3. `@property` getters without setters: Exposes read-only views, preventing arbitrary reassignment like `account.balance = -100`.
4. Overriding `__setattr__`: Used in our `Money` value object to enforce absolute immutability.

#### 6. Why are mutable class attributes dangerous?
**Answer:** Class attributes defined on the class body (e.g., `_accounts = []`) are shared across all instances of that class. If an instance mutates this list via `self._accounts.append()`, it modifies state for every instance in the application, causing subtle cross-tenant data leaks and concurrency bugs. Attributes specific to an instance must always be initialized inside `__init__` on `self`.

#### 7. Explain Dependency Injection (DI).
**Answer:** Dependency Injection is a technique where an object receives its dependencies from outside rather than instantiating them itself. In our banking system:
```python
class BankingService:
    def __init__(self, account_repository: AccountRepository, transaction_repository: TransactionRepository):
        self._account_repo = account_repository
```
`BankingService` does not instantiate `SQLiteRepository`. This enables unit tests to inject `InMemoryAccountRepository` without disk I/O, and production to inject PostgreSQL or SQLite.

#### 8. How would you implement immutable objects in Python?
**Answer:** 
1. Use `@dataclass(frozen=True)` (used in our `Transaction`).
2. Use `NamedTuple` from `typing`.
3. Use custom classes with `__slots__` and override `__setattr__` to raise an `AttributeError` on modification (used in our `Money` class).

---

### Group B: SOLID & Architecture

#### 9. Explain all five SOLID principles using your banking system.
**Answer:** (See Section 2 table above: SRP, OCP, LSP, ISP, and DIP are each mapped with concrete examples from `Account`, `TransferService`, `InterestStrategy`, and `AccountRepository`).

#### 10. What happens if one class handles account creation, transfers, and notifications?
**Answer:** This creates a "God Class" violating SRP. Consequences:
- High coupling: Changes to notification logic (e.g., moving from Email to SMS/Kafka) risk breaking financial transfer logic.
- Poor testability: Testing account creation requires mocking SMTP servers and transfer state.
- Merge conflicts: Multiple engineers modifying the same class simultaneously.
- Fragility: Violates OCP; any new requirement causes widespread regression risks.

#### 11. How would you add a new account type without modifying existing services?
**Answer:** 
1. Create a new subclass:
```python
class FixedDepositAccount(Account):
    def _validate_withdrawal_invariants(self, amount: Money) -> None:
        if datetime.now(timezone.utc) < self._maturity_date:
            raise PrematureWithdrawalPenaltyException(...)
```
2. Register the creation helper in `AccountFactory`.
3. Because `TransferService`, `BankingService`, and `SQLiteRepository` depend on the abstract `Account` contract (LSP & DIP), they handle `FixedDepositAccount` without a single line of modification.

#### 12. Why use repository interfaces?
**Answer:** 
- Decouples business rules from persistence mechanisms (SQL, NoSQL, ORM, In-Memory).
- Eliminates tight coupling to database drivers.
- Makes unit tests fast, deterministic, and isolated from external database infrastructure.
- Supports future migrations (e.g., SQLite to DynamoDB) by writing a new implementation of `AccountRepository` without touching domain services.

#### 13. When would you avoid a design pattern?
**Answer:** When the problem domain does not have the corresponding complexity (avoiding YAGNI - You Aren't Gonna Need It). For example, introducing an Abstract Factory or CQRS/Event Sourcing for a system with only two account types and 10 queries/day adds unnecessary indirection, code bloat, and cognitive overhead. Design patterns are solutions to specific recurring forces; using them without the forces creates premature over-engineering.

---

### Group C: Advanced LLD & Concurrency

#### 14. How would you prevent race conditions during withdrawals?
**Answer:** 
- **In-Memory (Single Process):** Per-account re-entrant locks (`threading.RLock`). All checks and mutations (`self._balance = self._balance - amount`) execute inside `with self._lock:`.
- **Database (Multi-Process / Web Instances):**
  - **Pessimistic Locking:** `SELECT * FROM accounts WHERE account_id = ? FOR UPDATE;` in SQL. This places a row-level exclusive lock, serializing concurrent requests at the database tier.
  - **Optimistic Locking:** Store a `version` integer column. On update: `UPDATE accounts SET balance = :new, version = version + 1 WHERE account_id = :id AND version = :old_version;`. If row count updated is 0, another transaction updated first; retry or abort.

#### 15. How would you make transfers atomic?
**Answer:** 
1. **Application Level:** Two-phase execution with automatic compensating action (rollback refund on credit failure) inside ordered mutex locks.
2. **Database Level:** Database transaction block (`BEGIN TRANSACTION ... COMMIT`). Both the debit SQL and credit SQL execute within the same unit of work. If either fails, the DB engine triggers `ROLLBACK`, leaving zero partial state.
3. **Ledger Level:** Double-entry bookkeeping where a transfer creates exactly two balancing entries (debit from A, credit to B) tied to a single transfer UUID.

#### 16. How would you handle duplicate transfer requests (Idempotency)?
**Answer:** Every transfer request must carry an **Idempotency Key** generated by the client (e.g. UUID). The service checks `tx_repo.get_by_reference_id(idempotency_key)`. If found, it either returns the cached result of the original transaction or raises `DuplicateTransactionException`. In databases, a unique constraint on `transactions.reference_id` guarantees at the storage engine level that duplicate requests are rejected.

#### 17. How would you design an audit trail?
**Answer:** Financial audit trails must be **immutable append-only logs**. Every financial state change generates a `Transaction` record with:
- Unique `transaction_id`
- Target `account_id`
- `type` (DEPOSIT, WITHDRAWAL, TRANSFER_DEBIT, etc.)
- Exact `amount` and `currency`
- UTC `timestamp`
- `status` (COMPLETED, FAILED, REVERSED)
- `reference_id` (correlation ID)
- `failure_reason` (if failed)
Updates to historical transactions are strictly prohibited. In production, these stream to an immutable WORM (Write Once Read Many) store like AWS S3 Object Lock or Kafka topics.

#### 18. How would you support multiple currencies?
**Answer:** 
1. The `Money` value object requires matching currencies for arithmetic operations (`INR + INR` is valid, `INR + USD` raises `CurrencyMismatchException`).
2. Introduce an `ExchangeRateService` providing currency conversion:
```python
converted_money = exchange_service.convert(amount=money_usd, target_currency="INR")
```
3. Accounts maintain a declared base currency. Multi-currency transfers explicitly invoke conversion and record the exchange rate and commission in the ledger record.

#### 19. How would you handle database failures during operations?
**Answer:** 
1. Wrap storage operations in retry policies with exponential backoff and jitter for transient errors (connection timeouts, deadlocks).
2. For permanent errors, fail fast and return structured errors.
3. Use transactional outbox pattern: Store domain events in an `outbox` table in the same DB transaction as the state change, ensuring events are never published if the DB write fails.

#### 20. How would you scale this application to millions of accounts?
**Answer:** 
1. **Database Sharding:** Partition accounts horizontally by `customer_id` or hash of `account_id` across database clusters.
2. **Read/Write Splitting:** Read replicas for balance checking and transaction history queries; Primary instances for transactional balance mutations.
3. **Distributed Caching:** Redis caching for account metadata and cached read-only balances with TTL and cache-aside invalidation.
4. **Asynchronous Ledger Ingestion:** Balance updates write to a fast transactional store, while heavy reporting and analytics are fanned out to Kafka and written to clickhouse/Snowflake.

---

### Group D: Architecture Defense

#### 21. Why did you choose inheritance for account types?
**Answer:** Inheritance was chosen because `SavingsAccount` and `CurrentAccount` share identity, lifecycle states, currency, balance encapsulation, and the fundamental account contract (`deposit`, `withdraw`, `freeze`, `close`). Subclasses differ primarily in **invariant validation** (`_validate_withdrawal_invariants()`). This perfectly satisfies the "is-a" relationship and preserves Liskov Substitution. If they had radically divergent lifecycles or capabilities, composition would have been favored.

#### 22. Would you use inheritance or composition for interest calculation?
**Answer:** **Composition (Strategy Pattern).** If inheritance were used, adding different interest schemes (Simple, Compound, Tiered, Promotional) would require creating `SimpleInterestSavingsAccount`, `TieredInterestSavingsAccount`, etc., leading to combinatorial class explosion. With composition, `InterestStrategy` is passed as a dependency, allowing algorithms to change at runtime without modifying the account class.

#### 23. Why should account balance not be publicly mutable?
**Answer:** If `account.balance` were publicly mutable (`account.balance = 1000`), any external caller could bypass business rules (minimum balance, overdraft limits, account freeze checks, audit logging, currency validation, and concurrency locks). By encapsulating balance behind a read-only property and requiring all mutations to flow through `deposit()` and `withdraw()`, business invariants are strictly guaranteed.

#### 24. What changes if the banking system becomes distributed?
**Answer:** 
1. **Thread locks (`threading.RLock`) are insufficient:** They only protect memory within a single OS process. In a multi-pod or multi-server setup, distributed locking (e.g. Redis Redlock or Postgres row locks via `SELECT ... FOR UPDATE`) is mandatory.
2. **Transfers across shards/services require Distributed Transactions:** We cannot use a local DB transaction across two different database shards. We must implement the **Saga Pattern** (orchestrated or choreographed) with compensating transactions (e.g., if step 2 fails, trigger a compensating credit to step 1).
3. **Eventual Consistency:** Read queries (history, balance) may be eventually consistent, whereas mutation operations require linearizable consistency.

#### 25. How would you ensure correctness if two services update the same account?
**Answer:** 
1. **Single-Writer Principle:** Route all mutation commands for a given `account_id` to a single partition or actor (e.g., using Akka actors or Kafka partition keyed by `account_id`).
2. **Pessimistic Row-Level Locking:** In relational databases:
```sql
BEGIN;
SELECT balance FROM accounts WHERE account_id = 'SAV-001' FOR UPDATE;
-- compute balance --
UPDATE accounts SET balance = :new_balance WHERE account_id = 'SAV-001';
COMMIT;
```
3. **Optimistic Concurrency Control (OCC):** Add a `version` column. Updates check `WHERE account_id = :id AND version = :expected_version`. If another service modified the account first, the update fails and the operation retries.
