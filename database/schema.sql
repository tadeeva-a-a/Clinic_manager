-- СУБД: PostgreSQL
-- Создание структуры медицинской клиники.

DROP TABLE IF EXISTS medical_records CASCADE;
DROP TABLE IF EXISTS schedules CASCADE;
DROP TABLE IF EXISTS patients CASCADE;
DROP TABLE IF EXISTS doctors CASCADE;
DROP TABLE IF EXISTS diseases CASCADE;
DROP TABLE IF EXISTS persons CASCADE;

-- Общая сущность Person.
CREATE TABLE persons (
    person_id SERIAL PRIMARY KEY,
    full_name VARCHAR(200) NOT NULL,
    birth_date DATE NOT NULL
);

-- Дополнительные данные врача.
CREATE TABLE doctors (
    doctor_id INTEGER PRIMARY KEY
        REFERENCES persons(person_id)
        ON DELETE CASCADE,
    specialization VARCHAR(100) NOT NULL
);

-- Дополнительные данные пациента.
CREATE TABLE patients (
    patient_id INTEGER PRIMARY KEY
        REFERENCES persons(person_id)
        ON DELETE CASCADE
);

-- Справочник заболеваний.
CREATE TABLE diseases (
    disease_id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL UNIQUE
);

-- Расписание врачей.
CREATE TABLE schedules (
    schedule_id SERIAL PRIMARY KEY,
    doctor_id INTEGER NOT NULL
        REFERENCES doctors(doctor_id)
        ON DELETE CASCADE,
    room_number INTEGER NOT NULL,
    day_of_week VARCHAR(20) NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    CHECK (start_time < end_time)
);

-- История болезни.
CREATE TABLE medical_records (
    record_id SERIAL PRIMARY KEY,
    patient_id INTEGER NOT NULL
        REFERENCES patients(patient_id)
        ON DELETE CASCADE,
    doctor_id INTEGER NOT NULL
        REFERENCES doctors(doctor_id)
        ON DELETE RESTRICT,
    disease_id INTEGER NOT NULL
        REFERENCES diseases(disease_id)
        ON DELETE RESTRICT,
    visit_date DATE NOT NULL,
    notes TEXT DEFAULT ''
);

CREATE INDEX idx_schedules_doctor ON schedules(doctor_id);
CREATE INDEX idx_records_patient ON medical_records(patient_id);
CREATE INDEX idx_records_doctor ON medical_records(doctor_id);
CREATE INDEX idx_records_disease ON medical_records(disease_id);

INSERT INTO diseases (name) VALUES
    ('ОРВИ'),
    ('Гипертония'),
    ('Гастрит')
ON CONFLICT (name) DO NOTHING;
