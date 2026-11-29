"""
Value Object representing Money in financial operations.
Encapsulates amount (Decimal) and currency with immutability and precision safety.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Union
from banking_system.domain.exceptions import CurrencyMismatchException, InvalidAmountException

TWOPLACES = Decimal("0.01")


class Money:
    """
    Immutable Value Object representing an amount of money in a specific currency.
    Enforces Decimal arithmetic and prevents floating-point rounding errors.
    """
    __slots__ = ("_amount", "_currency")

    def __init__(self, amount: Union[Decimal, str, int], currency: str = "INR"):
        if isinstance(amount, float):
            raise TypeError("Floating-point numbers are prohibited for financial calculations. Use Decimal, str, or int.")
        
        try:
            dec_amount = Decimal(str(amount)) if not isinstance(amount, Decimal) else amount
        except Exception as e:
            raise InvalidAmountException(f"Invalid monetary value: {amount}") from e

        # Quantize to 2 decimal places using standard banker's/commercial rounding (ROUND_HALF_UP)
        object.__setattr__(self, "_amount", dec_amount.quantize(TWOPLACES, rounding=ROUND_HALF_UP))
        object.__setattr__(self, "_currency", currency.upper())

    @property
    def amount(self) -> Decimal:
        return self._amount

    @property
    def currency(self) -> str:
        return self._currency

    def _ensure_same_currency(self, other: "Money") -> None:
        if not isinstance(other, Money):
            raise TypeError(f"Cannot compare or operate Money with {type(other).__name__}")
        if self._currency != other._currency:
            raise CurrencyMismatchException(
                f"Currency mismatch: Cannot operate between {self._currency} and {other._currency}"
            )

    def is_positive(self) -> bool:
        return self._amount > Decimal("0.00")

    def is_negative(self) -> bool:
        return self._amount < Decimal("0.00")

    def is_zero(self) -> bool:
        return self._amount == Decimal("0.00")

    def __setattr__(self, name, value):
        raise AttributeError("Money is an immutable Value Object and cannot be modified.")

    def __add__(self, other: "Money") -> "Money":
        self._ensure_same_currency(other)
        return Money(self._amount + other._amount, self._currency)

    def __sub__(self, other: "Money") -> "Money":
        self._ensure_same_currency(other)
        return Money(self._amount - other._amount, self._currency)

    def __mul__(self, factor: Union[Decimal, int, str]) -> "Money":
        if isinstance(factor, float):
            raise TypeError("Multiplier must be Decimal, int, or str to prevent floating point inaccuracies.")
        dec_factor = Decimal(str(factor)) if not isinstance(factor, Decimal) else factor
        return Money(self._amount * dec_factor, self._currency)

    def __neg__(self) -> "Money":
        return Money(-self._amount, self._currency)

    def __abs__(self) -> "Money":
        return Money(abs(self._amount), self._currency)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return False
        return self._amount == other._amount and self._currency == other._currency

    def __lt__(self, other: "Money") -> bool:
        self._ensure_same_currency(other)
        return self._amount < other._amount

    def __le__(self, other: "Money") -> bool:
        self._ensure_same_currency(other)
        return self._amount <= other._amount

    def __gt__(self, other: "Money") -> bool:
        self._ensure_same_currency(other)
        return self._amount > other._amount

    def __ge__(self, other: "Money") -> bool:
        self._ensure_same_currency(other)
        return self._amount >= other._amount

    def __hash__(self) -> int:
        return hash((self._amount, self._currency))

    def __str__(self) -> str:
        return f"{self._currency} {self._amount:,.2f}"

    def __repr__(self) -> str:
        return f"Money('{self._amount}', '{self._currency}')"
