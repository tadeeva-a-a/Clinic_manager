-- Примеры SQL-запросов для демонстрации.

-- Все врачи.
SELECT p.person_id, p.full_name, p.birth_date,
       d.specialization
FROM persons p
JOIN doctors d ON d.doctor_id = p.person_id
ORDER BY p.full_name;

-- Все пациенты.
SELECT p.person_id, p.full_name, p.birth_date
FROM persons p
JOIN patients pt ON pt.patient_id = p.person_id
ORDER BY p.full_name;

-- Расписание врачей.
SELECT p.full_name, d.specialization,
       s.room_number, s.day_of_week,
       s.start_time, s.end_time
FROM schedules s
JOIN doctors d ON d.doctor_id = s.doctor_id
JOIN persons p ON p.person_id = d.doctor_id
ORDER BY p.full_name, s.day_of_week, s.start_time;

-- История болезни.
SELECT p.full_name AS patient,
       dctr.full_name AS doctor,
       dis.name AS disease,
       mr.visit_date,
       mr.notes
FROM medical_records mr
JOIN patients pt ON pt.patient_id = mr.patient_id
JOIN persons p ON p.person_id = pt.patient_id
JOIN doctors d ON d.doctor_id = mr.doctor_id
JOIN persons dctr ON dctr.person_id = d.doctor_id
JOIN diseases dis ON dis.disease_id = mr.disease_id
ORDER BY mr.visit_date DESC;

-- Статистика заболеваний.
SELECT d.name AS disease, COUNT(*) AS cases
FROM medical_records mr
JOIN diseases d ON d.disease_id = mr.disease_id
GROUP BY d.name
ORDER BY cases DESC;
