"""
Patient service – lookup and creation by phone number.
"""

from __future__ import annotations

from typing import Any

from database.db import get_pool


async def find_patient_by_phone(phone: str) -> dict[str, Any] | None:
    """Find a patient by phone number."""
    pool = get_pool()
    row = await pool.fetchrow(
        "SELECT * FROM patients WHERE phone = $1",
        phone,
    )
    return dict(row) if row else None


async def create_patient(
    name: str, phone: str, email: str | None = None
) -> dict[str, Any]:
    """Create a new patient record."""
    pool = get_pool()
    row = await pool.fetchrow(
        """
        INSERT INTO patients (name, phone, email)
        VALUES ($1, $2, $3)
        RETURNING *
        """,
        name,
        phone,
        email,
    )
    return dict(row)


async def get_or_create_patient(name: str, phone: str) -> dict[str, Any]:
    """Return existing patient by phone, or create a new one."""
    patient = await find_patient_by_phone(phone)
    if patient:
        return patient
    return await create_patient(name, phone)
