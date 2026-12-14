from database.db import Database
from models.doctor import Doctor
from models.patient import Patient
from models.medical_record import MedicalRecord
from models.schedule import Schedule
from repositories.doctor_repository import DoctorRepository
from repositories.patient_repository import PatientRepository
from repositories.disease_repository import DiseaseRepository
from repositories.schedule_repository import ScheduleRepository
from repositories.medical_record_repository import MedicalRecordRepository


class ClinicRegistry:
    """Фасад для работы администратора клиники."""

    def __init__(self, database: Database) -> None:
        self.database = database
        self.doctors = DoctorRepository(database)
        self.patients = PatientRepository(database)
        self.diseases = DiseaseRepository(database)
        self.schedules = ScheduleRepository(database)
        self.records = MedicalRecordRepository(database)

    def add_doctor(self, doctor: Doctor) -> int:
        return self.doctors.create(doctor)

    def get_doctor(self, doctor_id: int) -> Doctor | None:
        doctor = self.doctors.get_by_id(doctor_id)
        if doctor:
            doctor.schedule = self.schedules.get_by_doctor(doctor_id)
        return doctor

    def update_doctor(self, doctor: Doctor) -> None:
        self.doctors.update(doctor)

    def remove_doctor(self, doctor_id: int) -> None:
        self.doctors.delete(doctor_id)

    def get_doctors_list(self) -> list[str]:
        return [str(d) for d in self.doctors.get_all()]

    def get_doctor_schedule(self, doctor_id: int) -> list[str]:
        if self.doctors.get_by_id(doctor_id) is None:
            raise KeyError(f"Врач с id={doctor_id} не найден")
        return [
            str(s) for s in self.schedules.get_by_doctor(doctor_id)
        ]

    def add_schedule(
        self, doctor_id: int, schedule: Schedule
    ) -> int:
        return self.schedules.create(doctor_id, schedule)

    def add_patient(self, patient: Patient) -> int:
        return self.patients.create(patient)

    def get_patient(self, patient_id: int) -> Patient | None:
        patient = self.patients.get_by_id(patient_id)
        if patient:
            patient.records = self.records.get_by_patient(patient_id)
        return patient

    def update_patient(self, patient: Patient) -> None:
        self.patients.update(patient)

    def remove_patient(self, patient_id: int) -> None:
        self.patients.delete(patient_id)

    def add_disease(self, name: str):
        return self.diseases.create(name)

    def add_record(self, record: MedicalRecord) -> int:
        return self.records.create(record)

    def remove_record(self, record_id: int) -> None:
        self.records.delete(record_id)

    def get_patient_certificate(
        self, patient_id: int
    ) -> str | None:
        patient = self.get_patient(patient_id)

        if not patient or not patient.records:
            return None

        record = patient.records[-1]
        doctor = self.doctors.get_by_id(record.doctor_id)
        doctor_name = doctor.full_name if doctor else "неизвестен"

        return record.to_certificate(
            patient.full_name,
            doctor_name,
        )

    def get_disease_statistics(self) -> dict[str, int]:
        return self.records.get_disease_statistics()

    def update_patient_record(self, record: MedicalRecord) -> None:
        """Обновляет существующую медицинскую запись в БД."""
        self.records.update(record)
        self.database.commit()