"""
Interest Calculation Strategies adhering to Strategy Pattern and Open-Closed Principle.
"""

from abc import ABC, abstractmethod
from decimal import Decimal
from banking_system.domain.money import Money


class InterestStrategy(ABC):
    """Abstract Strategy interface for calculating interest."""
    @abstractmethod
    def calculate_interest(self, balance: Money) -> Money:
        pass


class SimpleInterestStrategy(InterestStrategy):
    """
    Computes simple annual interest: Interest = Balance * annual_rate * (time_period / 12)
    By default calculates 1 month of accrued interest.
    """
    def __init__(self, annual_rate: Decimal, months: int = 1):
        if annual_rate < Decimal("0.00"):
            raise ValueError("Interest rate cannot be negative.")
        self._annual_rate = annual_rate
        self._months = months

    def calculate_interest(self, balance: Money) -> Money:
        if not balance.is_positive():
            return Money("0.00", balance.currency)
        factor = (self._annual_rate * Decimal(str(self._months))) / Decimal("12")
        return balance * factor


class TieredInterestStrategy(InterestStrategy):
    """
    Tiered interest strategy:
    e.g. Balances up to ₹100,000 earn 3.5%, amounts above earn 5.0%.
    """
    def __init__(self, tier_limit: Money, base_rate: Decimal, premium_rate: Decimal, months: int = 1):
        self._tier_limit = tier_limit
        self._base_rate = base_rate
        self._premium_rate = premium_rate
        self._months = months

    def calculate_interest(self, balance: Money) -> Money:
        if not balance.is_positive():
            return Money("0.00", balance.currency)

        months_factor = Decimal(str(self._months)) / Decimal("12")

        if balance <= self._tier_limit:
            return balance * (self._base_rate * months_factor)
        else:
            base_interest = self._tier_limit * (self._base_rate * months_factor)
            excess = balance - self._tier_limit
            premium_interest = excess * (self._premium_rate * months_factor)
            return base_interest + premium_interest
