from dataclasses import dataclass, field
from .person import Person
from .medical_record import MedicalRecord


@dataclass
class Patient(Person):
    """Пациент, наследник Person."""

    records: list[MedicalRecord] = field(default_factory=list)

    @property
    def patient_id(self) -> int:
        return self.person_id

    def add_record(self, record: MedicalRecord) -> None:
        self.records.append(record)

    def get_records(self) -> list[MedicalRecord]:
        return self.records

    def __str__(self) -> str:
        return f"{self.full_name} ({self.birth_date.strftime('%d.%m.%Y')})"
