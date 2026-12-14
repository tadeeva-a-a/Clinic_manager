from dataclasses import dataclass
from datetime import date
from .disease import Disease


@dataclass
class MedicalRecord:
    record_id: int
    patient_id: int
    doctor_id: int
    diagnosis: Disease
    visit_date: date
    notes: str = ""

    def to_certificate(self, patient_name: str, doctor_name: str) -> str:
        return (
            "СПРАВКА\n"
            f"Пациент: {patient_name}\n"
            f"Врач: {doctor_name}\n"
            f"Дата приёма: {self.visit_date.strftime('%d.%m.%Y')}\n"
            f"Диагноз: {self.diagnosis}\n"
            f"Примечания: {self.notes or '-'}"
        )
