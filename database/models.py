"""
Pydantic models matching the PostgreSQL schema.
"""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Optional

from pydantic import BaseModel

# ---------- Doctor ----------


class Doctor(BaseModel):
    id: int
    name: str
    specialization: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    working_hours_start: time = time(9, 0)
    working_hours_end: time = time(17, 0)
    created_at: Optional[datetime] = None


# ---------- Patient ----------


class Patient(BaseModel):
    id: int
    name: str
    phone: str
    email: Optional[str] = None
    date_of_birth: Optional[date] = None
    created_at: Optional[datetime] = None


# ---------- Appointment ----------


class Appointment(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    appointment_time: datetime
    status: str = "scheduled"
    notes: Optional[str] = None
    created_at: Optional[datetime] = None


# ---------- Clinic Settings ----------


class ClinicSettings(BaseModel):
    id: int
    clinic_name: str
    address: Optional[str] = None
    phone: Optional[str] = None
    working_hours: Optional[str] = None
    emergency_contact: Optional[str] = None


# ---------- Appointment Log ----------


class AppointmentLog(BaseModel):
    id: int
    appointment_id: int
    action: str
    details: Optional[str] = None
    created_at: Optional[datetime] = None
