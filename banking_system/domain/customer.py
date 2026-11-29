"""
Domain Entity representing a Bank Customer.
"""

from datetime import datetime, timezone
import re
from typing import Optional


class Customer:
    """
    Customer entity encapsulating customer details, identity, and invariants.
    """
    def __init__(
        self,
        customer_id: str,
        name: str,
        email: str,
        phone: Optional[str] = None,
        created_at: Optional[datetime] = None
    ):
        if not customer_id or not customer_id.strip():
            raise ValueError("Customer ID cannot be empty.")
        if not name or not name.strip():
            raise ValueError("Customer name cannot be empty.")
        if not email or not self._is_valid_email(email):
            raise ValueError(f"Invalid email address: {email}")

        self._customer_id = customer_id.strip()
        self._name = name.strip()
        self._email = email.strip().lower()
        self._phone = phone.strip() if phone else ""
        self._created_at = created_at or datetime.now(timezone.utc)

    @staticmethod
    def _is_valid_email(email: str) -> bool:
        email_regex = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
        return bool(re.match(email_regex, email.strip()))

    @property
    def customer_id(self) -> str:
        return self._customer_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def email(self) -> str:
        return self._email

    @property
    def phone(self) -> str:
        return self._phone

    @property
    def created_at(self) -> datetime:
        return self._created_at

    def update_contact_info(self, email: Optional[str] = None, phone: Optional[str] = None) -> None:
        if email:
            if not self._is_valid_email(email):
                raise ValueError(f"Invalid email address: {email}")
            self._email = email.strip().lower()
        if phone is not None:
            self._phone = phone.strip()

    def __repr__(self) -> str:
        return f"Customer(id={self._customer_id!r}, name={self._name!r}, email={self._email!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Customer):
            return False
        return self._customer_id == other._customer_id

    def __hash__(self) -> int:
        return hash(self._customer_id)
