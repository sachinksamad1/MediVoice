-- =============================================
-- MediVoice Clinic AI – Database Schema
-- =============================================

-- Doctors table
CREATE TABLE doctors (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    specialization VARCHAR(100),
    phone VARCHAR(20),
    email VARCHAR(100),
    working_hours_start TIME DEFAULT '09:00',
    working_hours_end TIME DEFAULT '17:00',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Patients table (phone is used to identify returning callers)
CREATE TABLE patients (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) UNIQUE NOT NULL,
    email VARCHAR(100),
    date_of_birth DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Appointments table
CREATE TABLE appointments (
    id SERIAL PRIMARY KEY,
    patient_id INTEGER REFERENCES patients(id) ON DELETE CASCADE,
    doctor_id INTEGER REFERENCES doctors(id) ON DELETE CASCADE,
    appointment_time TIMESTAMP NOT NULL,
    status VARCHAR(20) DEFAULT 'scheduled',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Clinic settings table
CREATE TABLE clinic_settings (
    id SERIAL PRIMARY KEY,
    clinic_name VARCHAR(200) NOT NULL,
    address TEXT,
    phone VARCHAR(20),
    working_hours TEXT,
    emergency_contact VARCHAR(20)
);

-- Appointment audit log
CREATE TABLE appointment_logs (
    id SERIAL PRIMARY KEY,
    appointment_id INTEGER REFERENCES appointments(id) ON DELETE CASCADE,
    action VARCHAR(30) NOT NULL,
    details TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for fast phone-based patient lookup
CREATE INDEX idx_patients_phone ON patients(phone);

-- Index for appointment queries
CREATE INDEX idx_appointments_doctor_time ON appointments(doctor_id, appointment_time);
CREATE INDEX idx_appointments_patient ON appointments(patient_id);

-- =============================================
-- Seed Data
-- =============================================

-- Sample doctors
INSERT INTO doctors (name, specialization, phone, email, working_hours_start, working_hours_end)
VALUES
    ('Dr. Sharma', 'Dermatologist', '+911234567001', 'sharma@clinic.com', '09:00', '17:00'),
    ('Dr. Patel', 'Cardiologist', '+911234567002', 'patel@clinic.com', '10:00', '18:00'),
    ('Dr. Gupta', 'General Physician', '+911234567003', 'gupta@clinic.com', '08:00', '16:00'),
    ('Dr. Reddy', 'Orthopedic', '+911234567004', 'reddy@clinic.com', '09:00', '17:00');

-- Clinic settings
INSERT INTO clinic_settings (clinic_name, address, phone, working_hours, emergency_contact)
VALUES (
    'MediVoice Clinic',
    '123 Health Street, Medical District, Mumbai 400001',
    '+911234567000',
    'Monday to Saturday, 8:00 AM – 6:00 PM',
    '+911234567999'
);