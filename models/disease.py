from dataclasses import dataclass


@dataclass(frozen=True)
class Disease:
    disease_id: int
    name: str

    def __str__(self) -> str:
        return self.name
