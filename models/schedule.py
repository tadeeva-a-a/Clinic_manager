from dataclasses import dataclass
from datetime import time


@dataclass
class Schedule:
    room_number: int
    day_of_week: str
    start_time: time
    end_time: time

    def __str__(self) -> str:
        return (
            f"каб. {self.room_number}, {self.day_of_week} "
            f"{self.start_time.strftime('%H:%M')}-"
            f"{self.end_time.strftime('%H:%M')}"
        )
