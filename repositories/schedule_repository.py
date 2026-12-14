from database.db import Database
from models.schedule import Schedule


class ScheduleRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def create(self, doctor_id: int, schedule: Schedule) -> int:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO schedules
                    (doctor_id, room_number, day_of_week,
                     start_time, end_time)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING schedule_id
                """,
                (
                    doctor_id,
                    schedule.room_number,
                    schedule.day_of_week,
                    schedule.start_time,
                    schedule.end_time,
                ),
            )
            # ИСПРАВЛЕНО: обращаемся по ключу словаря
            return cursor.fetchone()["schedule_id"]

    def get_by_doctor(self, doctor_id: int) -> list[Schedule]:
        with self.database.cursor() as cursor:
            cursor.execute(
                """
                SELECT room_number, day_of_week,
                       start_time, end_time
                FROM schedules
                WHERE doctor_id=%s
                ORDER BY start_time
                """,
                (doctor_id,),
            )
            rows = cursor.fetchall()

        # ИСПРАВЛЕНО: достаем значения по именам, а не распаковываем строку
        return [
            Schedule(
                room_number=r["room_number"],
                day_of_week=r["day_of_week"],
                start_time=r["start_time"],
                end_time=r["end_time"],
            )
            for r in rows
        ]