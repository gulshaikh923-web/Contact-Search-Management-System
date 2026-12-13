"""Shared input validation and normalization helpers for contacts."""

import re
from typing import Optional, Tuple


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_CHAR_PATTERN = re.compile(r"^[0-9+\-() ]+$")

DEFAULT_CATEGORIES = (
    "General",
    "Family",
    "Friends",
    "Work",
    "University",
    "VIP",
)


def validate_contact_inputs(
    name: str,
    phone: str,
    email: str = "",
    address: str = "",
    category: str = "General",
    require_two_char_name: bool = True,
) -> Tuple[str, str, str, str, str]:
    """Validate and normalize contact fields.

    Returns (name, phone, email, address, category) or raises ValueError.
    """
    if not isinstance(name, str):
        raise ValueError("Full Name must be text.")
    clean_name = " ".join(name.strip().split())
    if not clean_name:
        raise ValueError("Full Name is required.")
    if require_two_char_name and len(clean_name) < 2:
        raise ValueError("Full Name must be at least 2 characters long.")
    if len(clean_name) > 100:
        raise ValueError("Full Name must be 100 characters or fewer.")
    if not any(ch.isalpha() for ch in clean_name):
        raise ValueError("Full Name must contain at least one letter.")

    if not isinstance(phone, str):
        raise ValueError("Phone Number must be text.")
    clean_phone = phone.strip()
    if not clean_phone:
        raise ValueError("Phone Number is required.")
    if any(ch.isalpha() for ch in clean_phone):
        raise ValueError("Phone Number must contain digits and no letters.")
    if not PHONE_CHAR_PATTERN.match(clean_phone):
        raise ValueError("Phone Number may only contain digits, spaces, +, -, and parentheses.")
    digit_count = sum(ch.isdigit() for ch in clean_phone)
    if digit_count < 4 or digit_count > 20:
        raise ValueError("Phone Number must contain between 4 and 20 digits.")

    if not isinstance(email, str):
        raise ValueError("Email must be text.")
    clean_email = email.strip()
    if clean_email:
        if len(clean_email) > 120:
            raise ValueError("Email must be 120 characters or fewer.")
        if not EMAIL_PATTERN.match(clean_email):
            raise ValueError("Please enter a valid email address (e.g., user@example.com).")

    if not isinstance(address, str):
        raise ValueError("Address must be text.")
    clean_address = address.strip()
    if len(clean_address) > 250:
        raise ValueError("Address must be 250 characters or fewer.")

    clean_category = normalize_category(category)
    return clean_name, clean_phone, clean_email, clean_address, clean_category


def normalize_category(category: Optional[str] = None) -> str:
    """Normalize category name, defaulting blank inputs to 'General'."""
    if category is None or not isinstance(category, str):
        return "General"
    cleaned = " ".join(category.strip().split())
    if not cleaned:
        return "General"
    if len(cleaned) > 40:
        raise ValueError("Category must be 40 characters or fewer.")
    return cleaned
