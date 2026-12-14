from dataclasses import dataclass
from datetime import date


@dataclass
class Person:
    """Общие сведения для врача и пациента."""

    person_id: int
    full_name: str
    birth_date: date

    def __str__(self) -> str:
        return (
            f"{self.full_name} "
            f"({self.birth_date.strftime('%d.%m.%Y')})"
        )
