from dataclasses import dataclass, field
from .person import Person
from .schedule import Schedule


@dataclass
class Doctor(Person):
    """Врач, наследник Person."""

    specialization: str = ""
    schedule: list[Schedule] = field(default_factory=list)

    @property
    def doctor_id(self) -> int:
        return self.person_id

    def add_schedule(self, entry: Schedule) -> None:
        self.schedule.append(entry)

    def remove_schedule(self, entry: Schedule) -> None:
        if entry in self.schedule:
            self.schedule.remove(entry)

    def get_schedule(self) -> list[Schedule]:
        return self.schedule

    def __str__(self) -> str:
        return f"{self.full_name} ({self.specialization})"
