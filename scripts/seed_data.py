"""
Seed script – populates the database with sample data for development.

Usage:
    python -m scripts.seed_data
"""

import asyncio
import os
import sys

import asyncpg
from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is not set.")

DOCTORS = [
    (
        "Dr. Sharma",
        "Dermatologist",
        "+919876543211",
        "sharma@clinic.com",
        "09:00",
        "17:00",
    ),
    (
        "Dr. Patel",
        "Cardiologist",
        "+919876543212",
        "patel@clinic.com",
        "10:00",
        "18:00",
    ),
    (
        "Dr. Gupta",
        "General Physician",
        "+919876543213",
        "gupta@clinic.com",
        "08:00",
        "16:00",
    ),
    ("Dr. Reddy", "Orthopedic", "+919876543214", "reddy@clinic.com", "09:00", "17:00"),
]

CLINIC = (
    "MediVoice Clinic",
    "123 Health Street, Medical District, Hyderabad 500001",
    "+919876543210",
    "Monday to Saturday, 8:00 AM - 6:00 PM",
    "+919876543210",
)


async def seed():
    conn = await asyncpg.connect(DATABASE_URL)

    # Seed doctors (skip if already exist)
    existing = await conn.fetchval("SELECT COUNT(*) FROM doctors")
    if existing == 0:
        for doc in DOCTORS:
            await conn.execute(
                """
                INSERT INTO doctors (
                    name, specialization, phone, email, working_hours_start, working_hours_end
                )
                VALUES ($1, $2, $3, $4, $5::TIME, $6::TIME)
                """,
                *doc,
            )
        print(f"✓ Inserted {len(DOCTORS)} doctors")
    else:
        print(f"⏭ Doctors table already has {existing} rows – skipping")

    # Seed clinic settings
    existing_clinic = await conn.fetchval("SELECT COUNT(*) FROM clinic_settings")
    if existing_clinic == 0:
        await conn.execute(
            """
            INSERT INTO clinic_settings (
                clinic_name, address, phone, working_hours, emergency_contact
            )
            VALUES ($1, $2, $3, $4, $5)
            """,
            *CLINIC,
        )
        print("✓ Inserted clinic settings")
    else:
        print("⏭ Clinic settings already exist – skipping")

    await conn.close()
    print("🎉 Seed complete!")


if __name__ == "__main__":
    asyncio.run(seed())
