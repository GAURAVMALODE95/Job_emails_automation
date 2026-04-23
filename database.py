from datetime import datetime

import mysql.connector
from mysql.connector import Error


class DatabaseLogger:
    def __init__(self, host: str, port: int, user: str, password: str, database: str):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.conn = None

    def connect(self) -> None:
        self.conn = mysql.connector.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.database,
            autocommit=False,
        )
        self._create_tables()

    def _create_tables(self) -> None:
        if self.conn is None:
            raise RuntimeError("Database connection is not initialized")

        create_logs = """
        CREATE TABLE IF NOT EXISTS email_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            lead_id VARCHAR(64) NOT NULL,
            recipient_email VARCHAR(255) NOT NULL,
            recipient_name VARCHAR(120) NOT NULL,
            company_name VARCHAR(200) NOT NULL,
            subject VARCHAR(255) NOT NULL,
            status ENUM('pending', 'sent', 'failed') NOT NULL,
            error_message TEXT NULL,
            created_at DATETIME NOT NULL,
            sent_at DATETIME NULL,
            INDEX idx_lead_id (lead_id),
            INDEX idx_recipient_email (recipient_email),
            INDEX idx_status (status)
        ) ENGINE=InnoDB;
        """

        with self.conn.cursor() as cursor:
            cursor.execute(create_logs)
        self.conn.commit()

    def create_email_log(
        self,
        lead_id: str,
        recipient_email: str,
        recipient_name: str,
        company_name: str,
        subject: str,
    ) -> int:
        if self.conn is None:
            raise RuntimeError("Database connection is not initialized")

        query = """
        INSERT INTO email_logs (
            lead_id, recipient_email, recipient_name, company_name, subject,
            status, error_message, created_at
        ) VALUES (%s, %s, %s, %s, %s, 'pending', NULL, %s)
        """
        now = datetime.utcnow()

        with self.conn.cursor() as cursor:
            cursor.execute(
                query,
                (
                    lead_id,
                    recipient_email,
                    recipient_name,
                    company_name,
                    subject,
                    now,
                ),
            )
            log_id = cursor.lastrowid
        self.conn.commit()
        return log_id

    def mark_sent(self, log_id: int) -> None:
        if self.conn is None:
            raise RuntimeError("Database connection is not initialized")

        query = """
        UPDATE email_logs
        SET status = 'sent', error_message = NULL, sent_at = %s
        WHERE id = %s
        """

        with self.conn.cursor() as cursor:
            cursor.execute(query, (datetime.utcnow(), log_id))
        self.conn.commit()

    def mark_failed(self, log_id: int, error_message: str) -> None:
        if self.conn is None:
            raise RuntimeError("Database connection is not initialized")

        query = """
        UPDATE email_logs
        SET status = 'failed', error_message = %s
        WHERE id = %s
        """

        with self.conn.cursor() as cursor:
            cursor.execute(query, (error_message, log_id))
        self.conn.commit()

    def close(self) -> None:
        if self.conn is not None and self.conn.is_connected():
            self.conn.close()
            self.conn = None


def format_db_error(error: Error) -> str:
    return f"MySQL error [{error.errno}]: {error.msg}" if error.errno else str(error)
