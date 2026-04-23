"""Entry point for sending cold emails and logging each attempt into MySQL."""

import os
import random
import smtplib
import time
from mysql.connector import Error

from config import Settings
from database import DatabaseLogger, format_db_error
from email_service import create_message, send_email
from recipients import RECIPIENTS


def main() -> None:
    settings = Settings.from_env()
    settings.validate()

    if not os.path.exists(settings.resume_path):
        raise FileNotFoundError(
            f"Resume not found at '{settings.resume_path}'. "
            "Update RESUME_PATH or place resume.pdf in this directory."
        )

    print("=" * 65)
    print("  Email Sender + MySQL Logger — Starting")
    print(f"  Sender     : {settings.sender_email}")
    print(f"  Resume     : {settings.resume_path}")
    print(f"  Recipients : {len(RECIPIENTS)}")
    print(f"  DB         : {settings.db_host}:{settings.db_port}/{settings.db_name}")
    print("=" * 65)

    db_logger = DatabaseLogger(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        database=settings.db_name,
    )

    success_count = 0
    failure_count = 0

    try:
        db_logger.connect()

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(settings.sender_email, settings.sender_password)
            print("  [OK] Authenticated with Gmail SMTP\n")

            for idx, (lead_id, recipient_email, recipient_name, company_name) in enumerate(RECIPIENTS, start=1):
                print(
                    f"  [{idx}/{len(RECIPIENTS)}] Sending to: {recipient_name} <{recipient_email}> "
                    f"| Company: {company_name} | Lead ID: {lead_id}"
                )

                log_id = db_logger.create_email_log(
                    lead_id=str(lead_id),
                    recipient_email=recipient_email,
                    recipient_name=recipient_name,
                    company_name=company_name,
                    subject=settings.email_subject,
                )

                message = create_message(
                    sender=settings.sender_email,
                    recipient_email=recipient_email,
                    recipient_name=recipient_name,
                    subject=settings.email_subject,
                    resume_path=settings.resume_path,
                )

                if message is None:
                    error_msg = f"Resume file not found: {settings.resume_path}"
                    db_logger.mark_failed(log_id, error_msg)
                    print(f"       [ERROR] {error_msg}")
                    failure_count += 1
                    continue

                sent, error_msg = send_email(
                    smtp_conn=server,
                    sender=settings.sender_email,
                    recipient_email=recipient_email,
                    message=message,
                )

                if sent:
                    db_logger.mark_sent(log_id)
                    print("       [OK] Sent successfully.")
                    success_count += 1
                else:
                    db_logger.mark_failed(log_id, error_msg or "Unknown send failure")
                    print(f"       [ERROR] {error_msg}")
                    failure_count += 1

                if idx < len(RECIPIENTS):
                    delay = random.randint(settings.delay_min, settings.delay_max)
                    print(f"       Waiting {delay}s before next email...\n")
                    time.sleep(delay)

    except Error as db_error:
        print(f"\n[FATAL] Database connection/query failed: {format_db_error(db_error)}")
        print("Check DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME in .env")
        return
    except smtplib.SMTPAuthenticationError:
        print(
            "\n[FATAL] Authentication failed. "
            "Make sure EMAIL_PASSWORD is your Gmail App Password."
        )
        return
    except ConnectionRefusedError:
        print("\n[FATAL] Could not connect to Gmail SMTP. Check your internet connection.")
        return
    finally:
        db_logger.close()

    print("\n" + "=" * 65)
    print(f"  Done. [OK] {success_count} sent   [X] {failure_count} failed")
    print("=" * 65)


if __name__ == "__main__":
    main()