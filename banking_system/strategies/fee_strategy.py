"""
Fee Calculation Strategies adhering to Strategy Pattern and Open-Closed Principle.
"""

from abc import ABC, abstractmethod
from decimal import Decimal
from banking_system.domain.money import Money


class FeeStrategy(ABC):
    """Abstract Strategy interface for calculating fees on transactions or balances."""
    @abstractmethod
    def calculate_fee(self, amount: Money, current_balance: Money) -> Money:
        pass


class ZeroFeeStrategy(FeeStrategy):
    """No fees applied."""
    def calculate_fee(self, amount: Money, current_balance: Money) -> Money:
        return Money("0.00", amount.currency)


class FlatFeeStrategy(FeeStrategy):
    """Fixed fee per transaction."""
    def __init__(self, flat_fee: Money):
        self._flat_fee = flat_fee

    def calculate_fee(self, amount: Money, current_balance: Money) -> Money:
        return self._flat_fee


class OverdraftFeeStrategy(FeeStrategy):
    """
    Applies fee only if account balance is negative or if transaction causes overdraft.
    """
    def __init__(self, percentage_fee: Decimal = Decimal("0.02")):
        self._percentage_fee = percentage_fee

    def calculate_fee(self, amount: Money, current_balance: Money) -> Money:
        resulting_balance = current_balance - amount
        if resulting_balance.is_negative():
            overdrawn_amount = abs(resulting_balance)
            return overdrawn_amount * self._percentage_fee
        return Money("0.00", amount.currency)
