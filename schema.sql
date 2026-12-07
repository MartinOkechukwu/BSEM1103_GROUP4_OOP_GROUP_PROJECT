-- Community Health Clinic schema for PostgreSQL
-- Run this in pgAdmin Query Tool while connected to patient_record_system.
-- If you already restored your supplied DATABASE ASSIGMENT backup, do not
-- run this file; the backup already contains these tables.

CREATE TABLE IF NOT EXISTS public.patients (
    patient_id SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    date_of_birth DATE NOT NULL,
    gender VARCHAR(10) NOT NULL,
    phone VARCHAR(20),
    email VARCHAR(100),
    address TEXT,
    blood_group VARCHAR(5),
    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS public.doctors (
    doctor_id SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    specialization VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    email VARCHAR(100) UNIQUE,
    department VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS public.appointments (
    appointment_id SERIAL PRIMARY KEY,
    patient_id INTEGER NOT NULL REFERENCES public.patients(patient_id) ON DELETE CASCADE,
    doctor_id INTEGER NOT NULL REFERENCES public.doctors(doctor_id) ON DELETE RESTRICT,
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    reason TEXT,
    status VARCHAR(20) DEFAULT 'Scheduled'
      CHECK (status IN ('Scheduled', 'Completed', 'Cancelled'))
);

CREATE TABLE IF NOT EXISTS public.medical_records (
    record_id SERIAL PRIMARY KEY,
    patient_id INTEGER NOT NULL REFERENCES public.patients(patient_id),
    doctor_id INTEGER NOT NULL REFERENCES public.doctors(doctor_id),
    record_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    symptoms TEXT NOT NULL,
    diagnosis TEXT NOT NULL,
    treatment TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS public.prescriptions (
    prescription_id SERIAL PRIMARY KEY,
    record_id INTEGER NOT NULL REFERENCES public.medical_records(record_id),
    medication_name VARCHAR(100) NOT NULL,
    dosage VARCHAR(100) NOT NULL,
    frequency VARCHAR(100),
    duration VARCHAR(50),
    prescription_date DATE DEFAULT CURRENT_DATE
);

CREATE TABLE IF NOT EXISTS public.users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role VARCHAR(20) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE OR REPLACE FUNCTION public.prevent_double_booking()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM public.appointments
        WHERE doctor_id = NEW.doctor_id
          AND appointment_date = NEW.appointment_date
          AND appointment_time = NEW.appointment_time
          AND status <> 'Cancelled'
          AND appointment_id IS DISTINCT FROM NEW.appointment_id
    ) THEN
        RAISE EXCEPTION 'This doctor already has an appointment at this date and time.';
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_prevent_double_booking ON public.appointments;
CREATE TRIGGER trg_prevent_double_booking
BEFORE INSERT OR UPDATE ON public.appointments
FOR EACH ROW EXECUTE FUNCTION public.prevent_double_booking();

CREATE OR REPLACE VIEW public.view_patient_information AS
SELECT patient_id, first_name, last_name, date_of_birth, gender, phone,
       email, address, blood_group, registration_date
FROM public.patients;

CREATE OR REPLACE VIEW public.view_appointment_details AS
SELECT a.appointment_id, p.first_name AS patient_first_name,
       p.last_name AS patient_last_name, d.first_name AS doctor_first_name,
       d.last_name AS doctor_last_name, d.specialization,
       a.appointment_date, a.appointment_time, a.reason, a.status
FROM public.appointments a
JOIN public.patients p ON a.patient_id = p.patient_id
JOIN public.doctors d ON a.doctor_id = d.doctor_id;

CREATE OR REPLACE VIEW public.view_medical_history AS
SELECT m.record_id, p.patient_id, p.first_name, p.last_name,
       d.first_name AS doctor_first_name, d.last_name AS doctor_last_name,
       m.record_date, m.symptoms, m.diagnosis, m.treatment, m.notes
FROM public.medical_records m
JOIN public.patients p ON m.patient_id = p.patient_id
JOIN public.doctors d ON m.doctor_id = d.doctor_id;
