"""
Doctor service – availability checks and doctor queries.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Any

from database.db import get_pool


async def get_doctors() -> list[dict[str, Any]]:
    """Return all doctors."""
    pool = get_pool()
    rows = await pool.fetch("SELECT * FROM doctors ORDER BY name")
    return [dict(r) for r in rows]


async def get_doctor_by_name(name: str) -> dict[str, Any] | None:
    """Find a doctor by name (case-insensitive partial match)."""
    pool = get_pool()
    row = await pool.fetchrow(
        "SELECT * FROM doctors WHERE LOWER(name) LIKE LOWER($1) LIMIT 1",
        f"%{name}%",
    )
    return dict(row) if row else None


async def check_doctor_availability(
    doctor_name: str,
    target_date: str,
) -> dict[str, Any]:
    """
    Return available 30-minute slots for a doctor on a given date.

    Parameters
    ----------
    doctor_name : str
        Full or partial doctor name.
    target_date : str
        Date string in YYYY-MM-DD format.
    """
    doctor = await get_doctor_by_name(doctor_name)
    if not doctor:
        return {"error": f"Doctor '{doctor_name}' not found."}

    try:
        check_date = date.fromisoformat(target_date)
    except ValueError:
        return {"error": f"Invalid date format: '{target_date}'. Use YYYY-MM-DD."}

    pool = get_pool()

    # Fetch existing appointments on that day
    booked_rows = await pool.fetch(
        """
        SELECT appointment_time FROM appointments
        WHERE doctor_id = $1
          AND appointment_time::date = $2
          AND status NOT IN ('cancelled')
        """,
        doctor["id"],
        check_date,
    )
    booked_times = {row["appointment_time"].strftime("%H:%M") for row in booked_rows}

    # Generate 30-minute slots within working hours
    start = doctor.get("working_hours_start", time(9, 0))
    end = doctor.get("working_hours_end", time(17, 0))

    slots: list[str] = []
    current = datetime.combine(check_date, start)
    end_dt = datetime.combine(check_date, end)

    while current < end_dt:
        slot_str = current.strftime("%H:%M")
        if slot_str not in booked_times:
            slots.append(slot_str)
        current += timedelta(minutes=30)

    return {
        "doctor": doctor["name"],
        "specialization": doctor.get("specialization"),
        "date": target_date,
        "available_slots": slots,
    }
