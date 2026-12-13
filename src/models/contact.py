"""Contact data model definition.

Defines the core Contact entity used across the DSA structures,
database persistence layer, service layer, and Tkinter GUI.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Contact:
    """Represents a single contact record in the system."""

    name: str
    phone: str
    email: str = ""
    address: str = ""
    category: str = "General"
    is_favorite: bool = False
    contact_id: Optional[int] = None
    created_at: Optional[str] = None

    @property
    def id(self) -> Optional[int]:
        """Return the database primary key for this contact."""
        return self.contact_id
