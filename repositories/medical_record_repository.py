from database.db import Database
from models.disease import Disease
from models.medical_record import MedicalRecord


class MedicalRecordRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def create(self, record: MedicalRecord) -> int:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO medical_records
                    (patient_id, doctor_id, disease_id,
                     visit_date, notes)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING record_id
                """,
                (
                    record.patient_id,
                    record.doctor_id,
                    record.diagnosis.disease_id,
                    record.visit_date,
                    record.notes,
                ),
            )
            return cursor.fetchone()[0]

    def get_by_patient(
        self, patient_id: int
    ) -> list[MedicalRecord]:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                SELECT mr.record_id, mr.patient_id, mr.doctor_id,
                       d.disease_id, d.name,
                       mr.visit_date, mr.notes
                FROM medical_records mr
                JOIN diseases d ON d.disease_id=mr.disease_id
                WHERE mr.patient_id=%s
                ORDER BY mr.visit_date
                """,
                (patient_id,),
            )
            rows = cursor.fetchall()

        return [
            MedicalRecord(
                record_id=r["record_id"],
                patient_id=r["patient_id"],
                doctor_id=r["doctor_id"],
                diagnosis=Disease(r["disease_id"], r["name"]),
                visit_date=r["visit_date"],
                notes=r["notes"] or "",
            )
            for r in rows
        ]

    def delete(self, record_id: int) -> None:
        with self.database.cursor() as cursor:
            cursor.execute(
                "DELETE FROM medical_records WHERE record_id=%s",
                (record_id,),
            )

    def get_disease_statistics(self) -> dict[str, int]:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                SELECT d.name, COUNT(mr.record_id)
                FROM medical_records mr
                JOIN diseases d ON d.disease_id=mr.disease_id
                GROUP BY d.name
                ORDER BY COUNT(mr.record_id) DESC, d.name
                """
            )
            rows = cursor.fetchall()
        return {r["name"]: r["count"] for r in rows}
