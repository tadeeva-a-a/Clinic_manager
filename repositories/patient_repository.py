from database.db import Database
from models.patient import Patient


class PatientRepository:
    """CRUD для пациента."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def create(self, patient: Patient) -> int:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO persons (full_name, birth_date)
                VALUES (%s, %s)
                RETURNING person_id
                """,
                (patient.full_name, patient.birth_date),
            )
            person_id = cursor.fetchone()[0]

            cursor.execute(
                "INSERT INTO patients (patient_id) VALUES (%s)",
                (person_id,),
            )
        return person_id

    def get_by_id(self, patient_id: int) -> Patient | None:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                SELECT p.person_id, p.full_name,
                       p.birth_date
                FROM persons p
                JOIN patients pt ON pt.patient_id = p.person_id
                WHERE pt.patient_id = %s
                """,
                (patient_id,),
            )
            row = cursor.fetchone()

        if row is None:
            return None

        return Patient(
            person_id=row["person_id"],
            full_name=row["full_name"],
            birth_date=row["birth_date"],
        )

    def get_all(self) -> list[Patient]:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                SELECT p.person_id, p.full_name,
                       p.birth_date
                FROM persons p
                JOIN patients pt ON pt.patient_id = p.person_id
                ORDER BY p.full_name
                """
            )
            rows = cursor.fetchall()

        return [
            Patient(
                person_id=r["person_id"],
                full_name=r["full_name"],
                birth_date=r["birth_date"],
            )
            for r in rows
        ]

    def update(self, patient: Patient) -> None:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                UPDATE persons
                SET full_name=%s, birth_date=%s
                WHERE person_id=%s
                """,
                (
                    patient.full_name,
                    patient.birth_date,
                    patient.patient_id,
                ),
            )

    def delete(self, patient_id: int) -> None:
        with self.database.cursor() as cursor:
            cursor.execute(
                "DELETE FROM persons WHERE person_id=%s",
                (patient_id,),
            )
