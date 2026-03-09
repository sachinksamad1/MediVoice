"""
Appointment service – book, cancel, reschedule, find.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from database.db import get_pool
from services.patient_service import get_or_create_patient
from services.doctor_service import get_doctor_by_name


async def _log_action(
    appointment_id: int, action: str, details: str | None = None
) -> None:
    """Write an entry to the appointment_logs table."""
    pool = get_pool()
    await pool.execute(
        "INSERT INTO appointment_logs (appointment_id, action, details) VALUES ($1, $2, $3)",
        appointment_id,
        action,
        details,
    )


async def book_appointment(
    patient_name: str,
    patient_phone: str,
    doctor_name: str,
    appointment_time: str,
) -> dict[str, Any]:
    """
    Book a new appointment.

    Parameters
    ----------
    patient_name : str
    patient_phone : str
    doctor_name : str
    appointment_time : str   ISO datetime, e.g. "2026-03-10T10:00"
    """
    doctor = await get_doctor_by_name(doctor_name)
    if not doctor:
        return {"error": f"Doctor '{doctor_name}' not found."}

    try:
        appt_dt = datetime.fromisoformat(appointment_time)
    except ValueError:
        return {"error": f"Invalid datetime format: '{appointment_time}'."}

    patient = await get_or_create_patient(patient_name, patient_phone)

    pool = get_pool()

    # Check for conflicts
    conflict = await pool.fetchrow(
        """
        SELECT id FROM appointments
        WHERE doctor_id = $1
          AND appointment_time = $2
          AND status NOT IN ('cancelled')
        """,
        doctor["id"],
        appt_dt,
    )
    if conflict:
        return {"error": "That time slot is already booked. Please choose another."}

    row = await pool.fetchrow(
        """
        INSERT INTO appointments (patient_id, doctor_id, appointment_time, status)
        VALUES ($1, $2, $3, 'scheduled')
        RETURNING *
        """,
        patient["id"],
        doctor["id"],
        appt_dt,
    )
    appt = dict(row)
    await _log_action(appt["id"], "booked")

    return {
        "message": "Appointment confirmed.",
        "appointment_id": appt["id"],
        "doctor": doctor["name"],
        "date": appt_dt.strftime("%d %B %Y"),
        "time": appt_dt.strftime("%I:%M %p"),
    }


async def cancel_appointment(appointment_id: int) -> dict[str, Any]:
    """Cancel an appointment by ID."""
    pool = get_pool()
    row = await pool.fetchrow(
        "SELECT * FROM appointments WHERE id = $1", appointment_id
    )
    if not row:
        return {"error": f"Appointment {appointment_id} not found."}
    if row["status"] == "cancelled":
        return {"error": "Appointment is already cancelled."}

    await pool.execute(
        "UPDATE appointments SET status = 'cancelled' WHERE id = $1",
        appointment_id,
    )
    await _log_action(appointment_id, "cancelled")
    return {"message": f"Appointment {appointment_id} has been cancelled."}


async def reschedule_appointment(
    appointment_id: int,
    new_time: str,
) -> dict[str, Any]:
    """Reschedule an appointment to a new time."""
    pool = get_pool()
    row = await pool.fetchrow(
        "SELECT * FROM appointments WHERE id = $1", appointment_id
    )
    if not row:
        return {"error": f"Appointment {appointment_id} not found."}

    try:
        new_dt = datetime.fromisoformat(new_time)
    except ValueError:
        return {"error": f"Invalid datetime format: '{new_time}'."}

    # Check conflict at new time
    conflict = await pool.fetchrow(
        """
        SELECT id FROM appointments
        WHERE doctor_id = $1
          AND appointment_time = $2
          AND status NOT IN ('cancelled')
          AND id != $3
        """,
        row["doctor_id"],
        new_dt,
        appointment_id,
    )
    if conflict:
        return {"error": "That new time slot is already booked."}

    await pool.execute(
        "UPDATE appointments SET appointment_time = $1, status = 'rescheduled' WHERE id = $2",
        new_dt,
        appointment_id,
    )
    await _log_action(appointment_id, "rescheduled", f"New time: {new_dt.isoformat()}")

    return {
        "message": f"Appointment {appointment_id} rescheduled.",
        "new_date": new_dt.strftime("%d %B %Y"),
        "new_time": new_dt.strftime("%I:%M %p"),
    }


async def find_appointment_by_phone(phone: str) -> dict[str, Any]:
    """Find the most recent active appointment for a phone number."""
    pool = get_pool()
    row = await pool.fetchrow(
        """
        SELECT a.*, d.name AS doctor_name, d.specialization
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        JOIN doctors d ON a.doctor_id = d.id
        WHERE p.phone = $1
          AND a.status NOT IN ('cancelled', 'completed')
        ORDER BY a.appointment_time DESC
        LIMIT 1
        """,
        phone,
    )
    if not row:
        return {"error": "No active appointment found for this phone number."}

    appt = dict(row)
    return {
        "appointment_id": appt["id"],
        "doctor": appt["doctor_name"],
        "specialization": appt.get("specialization"),
        "date": appt["appointment_time"].strftime("%d %B %Y"),
        "time": appt["appointment_time"].strftime("%I:%M %p"),
        "status": appt["status"],
    }
