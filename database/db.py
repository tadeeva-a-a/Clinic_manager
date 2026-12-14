import logging

import psycopg2
from psycopg2.extras import RealDictCursor


logger = logging.getLogger(__name__)


class Database:
    def __init__(self):
        self.connection = None
        self.connect()

    def connect(self):
        try:
            self.connection = psycopg2.connect(
                dbname="clinic",
                user="postgres",
                password="1111",
                host="localhost",
                port="5432",
                client_encoding="UTF8"
            )

            self.connection.set_client_encoding("UTF8")

            logger.info(
                "Установлено соединение с базой данных PostgreSQL"
            )

        except psycopg2.Error as error:
            logger.exception(
                "Не удалось подключиться к PostgreSQL"
            )

            raise RuntimeError(
                f"Не удалось подключиться к PostgreSQL: {error}"
            ) from error

    def cursor(self):
        if self.connection is None or self.connection.closed:
            self.connect()

        return self.connection.cursor(
            cursor_factory=RealDictCursor
        )

    def commit(self):
        self.connection.commit()

    def rollback(self):
        if (
            self.connection is not None
            and not self.connection.closed
        ):
            self.connection.rollback()

    def close(self):
        if (
            self.connection is not None
            and not self.connection.closed
        ):
            self.connection.close()
            logger.debug(
                "Соединение с базой данных закрыто"
            )