import os
import smtplib
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def build_email_body(recipient_name: str) -> str:
    return f"""Hello {recipient_name},

I hope you are doing well.

I came across the Data Science Analyst role at Citi (Job ID: 26954427) and found it very aligned with my skills and career goals. I am reaching out to kindly ask if you could refer me for this position.

I have completed my B.E. in Artificial Intelligence & Data Science and have hands-on experience with Python, Pandas, NumPy, and Scikit-Learn. I have also worked on projects involving machine learning and data analysis, which helped me build a strong foundation in this field.

I am very interested in contributing to Citi and learning in a professional environment. I have attached my resume for your reference.

It would mean a lot if you could consider referring me. Thank you for your time and support.

Warm regards,
Gaurav Malode
"""


def attach_resume(message: MIMEMultipart, file_path: str) -> bool:
    if not os.path.exists(file_path):
        return False

    with open(file_path, "rb") as attachment:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(attachment.read())

    encoders.encode_base64(part)
    file_name = os.path.basename(file_path)
    part.add_header("Content-Disposition", f"attachment; filename={file_name}")
    message.attach(part)
    return True


def create_message(
    sender: str,
    recipient_email: str,
    recipient_name: str,
    subject: str,
    resume_path: str,
) -> MIMEMultipart | None:
    message = MIMEMultipart("mixed")
    message["From"] = sender
    message["To"] = recipient_email
    message["Subject"] = subject

    body = build_email_body(recipient_name)
    message.attach(MIMEText(body, "plain", "utf-8"))

    if not attach_resume(message, resume_path):
        return None

    return message


def send_email(
    smtp_conn: smtplib.SMTP,
    sender: str,
    recipient_email: str,
    message: MIMEMultipart,
) -> tuple[bool, str | None]:
    try:
        smtp_conn.sendmail(sender, recipient_email, message.as_string())
        return True, None
    except smtplib.SMTPRecipientsRefused:
        return False, "Recipient address rejected by server"
    except smtplib.SMTPDataError as exc:
        return False, f"SMTP data error: {exc}"
    except Exception as exc:
        return False, f"Unexpected error: {exc}"
