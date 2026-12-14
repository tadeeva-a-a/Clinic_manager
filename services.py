"""Сервисный слой: четыре запроса администратора регистратуры.

Соответствует заданию курсового проекта:
  • список врачей и их специализация;
  • график работы врачей (кабинет, дни, часы приёма);
  • справка о болезни пациента;
  • количество заболеваний по каждому виду болезни.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from services.clinic_registry import ClinicRegistry
from models.doctor import Doctor
from models.medical_record import MedicalRecord


@dataclass(frozen=True)
class DoctorInfo:
    """DTO для отчёта «список врачей и специализации»."""
    doctor_id: int
    full_name: str
    specialization: str


@dataclass(frozen=True)
class ScheduleEntry:
    """DTO для отчёта «график работы врача»."""
    doctor_id: int
    doctor_name: str
    room_number: int
    day_of_week: str
    start_time: str
    end_time: str


class AdminQueryService:
    """Фасад четырёх запросов администратора регистратуры."""

    def __init__(self, registry: ClinicRegistry) -> None:
        self.registry = registry

    # 1. Список врачей и их специализации -------------------------------
    def list_doctors(self) -> list[DoctorInfo]:
        return [
            DoctorInfo(d.person_id, d.full_name, d.specialization)
            for d in self.registry.doctors.get_all()
        ]

    # 2. График работы врачей -------------------------------------------
    def list_schedules(self, doctor_id: int | None = None) -> list[ScheduleEntry]:
        doctors = (
            [self.registry.get_doctor(doctor_id)]
            if doctor_id is not None
            else self.registry.doctors.get_all()
        )
        result: list[ScheduleEntry] = []
        for doctor in doctors:
            if doctor is None:
                continue
            for s in self.registry.schedules.get_by_doctor(doctor.doctor_id):
                result.append(ScheduleEntry(
                    doctor_id=doctor.doctor_id,
                    doctor_name=doctor.full_name,
                    room_number=s.room_number,
                    day_of_week=s.day_of_week,
                    start_time=s.start_time.strftime("%H:%M"),
                    end_time=s.end_time.strftime("%H:%M"),
                ))
        return result

    # 3. Справка о болезни пациента -------------------------------------
    def get_certificate(self, patient_id: int) -> str | None:
        return self.registry.get_patient_certificate(patient_id)

    # 4. Количество заболеваний по каждому виду -------------------------
    def disease_statistics(self) -> dict[str, int]:
        return self.registry.get_disease_statistics()