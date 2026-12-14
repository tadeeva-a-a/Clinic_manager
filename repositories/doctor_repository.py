from database.db import Database
from models.doctor import Doctor


class DoctorRepository:
    """CRUD для врача."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def create(self, doctor: Doctor) -> int:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO persons (full_name, birth_date)
                VALUES (%s, %s)
                RETURNING person_id
                """,
                (doctor.full_name, doctor.birth_date),
            )
            # ИСПРАВЛЕНИЕ: берем значение по имени колонки, а не по индексу
            person_id = cursor.fetchone()["person_id"]

            cursor.execute(
                """
                INSERT INTO doctors (doctor_id, specialization)
                VALUES (%s, %s)
                """,
                (person_id, doctor.specialization),
            )
        return person_id

    def get_by_id(self, doctor_id: int) -> Doctor | None:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                SELECT p.person_id, p.full_name, p.birth_date,
                       d.specialization
                FROM persons p
                JOIN doctors d ON d.doctor_id = p.person_id
                WHERE d.doctor_id = %s
                """,
                (doctor_id,),
            )
            row = cursor.fetchone()

        if row is None:
            return None

        return Doctor(
            person_id=row["person_id"],
            full_name=row["full_name"],
            birth_date=row["birth_date"],
            specialization=row["specialization"],
        )

    def get_all(self) -> list[Doctor]:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                SELECT p.person_id, p.full_name, p.birth_date,
                       d.specialization
                FROM persons p
                JOIN doctors d ON d.doctor_id = p.person_id
                ORDER BY p.full_name
                """
            )
            rows = cursor.fetchall()

        return [
            Doctor(
                person_id=r["person_id"],
                full_name=r["full_name"],
                birth_date=r["birth_date"],
                specialization=r["specialization"],
            )
            for r in rows
        ]

    def update(self, doctor: Doctor) -> None:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                UPDATE persons
                SET full_name=%s, birth_date=%s
                WHERE person_id=%s
                """,
                (
                    doctor.full_name,
                    doctor.birth_date,
                    doctor.doctor_id,
                ),
            )
            cursor.execute(
                """
                UPDATE doctors
                SET specialization=%s
                WHERE doctor_id=%s
                """,
                (doctor.specialization, doctor.doctor_id),
            )

    def delete(self, doctor_id: int) -> None:
        with self.database.cursor() as cursor:
            cursor.execute(
                "DELETE FROM persons WHERE person_id=%s",
                (doctor_id,),
            )
