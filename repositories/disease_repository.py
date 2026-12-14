from database.db import Database
from models.disease import Disease


class DiseaseRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def create(self, name: str) -> Disease:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO diseases (name)
                VALUES (%s)
                RETURNING disease_id, name
                """,
                (name,),
            )
            row = cursor.fetchone()
        return Disease(*row)

    def get_by_id(self, disease_id: int) -> Disease | None:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                SELECT disease_id, name
                FROM diseases
                WHERE disease_id=%s
                """,
                (disease_id,),
            )
            row = cursor.fetchone()
        return Disease(*row) if row else None

    def get_all(self) -> list[Disease]:
        with self.database.cursor() as cursor:
            cursor.execute(
                "SELECT disease_id, name FROM diseases ORDER BY name"
            )
            rows = cursor.fetchall()
        return [Disease(*row) for row in rows]
