"""
Custom exceptions for the Banking System domain and application layers.
"""

class BankingException(Exception):
    """Base exception for all banking operations."""
    pass


class InvalidAmountException(BankingException):
    """Raised when an operation is attempted with an invalid amount (e.g. <= 0 or wrong precision)."""
    pass


class InsufficientFundsException(BankingException):
    """Raised when a withdrawal or transfer exceeds available balance and overdraft limits."""
    pass


class MinimumBalanceBreachedException(BankingException):
    """Raised when an operation would drop the balance below the account's minimum required balance."""
    pass


class AccountNotFoundException(BankingException):
    """Raised when an account ID cannot be found."""
    pass


class CustomerNotFoundException(BankingException):
    """Raised when a customer ID cannot be found."""
    pass


class AccountFrozenException(BankingException):
    """Raised when an operation is attempted on a frozen account."""
    pass


class AccountClosedException(BankingException):
    """Raised when an operation is attempted on a closed account."""
    pass


class InvalidAccountStateException(BankingException):
    """Raised when an illegal account state transition is requested."""
    pass


class TransferFailedException(BankingException):
    """Raised when a fund transfer fails and is rolled back."""
    pass


class DuplicateTransactionException(BankingException):
    """Raised when an idempotency key or transaction ID is reused."""
    pass


class CurrencyMismatchException(BankingException):
    """Raised when an operation involves accounts or money of differing currencies without conversion."""
    pass
