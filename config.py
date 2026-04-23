import os
from dataclasses import dataclass


def load_env_file(env_path: str = ".env") -> None:
    """Load simple KEY=VALUE pairs from a local .env file into os.environ."""
    if not os.path.exists(env_path):
        return

    with open(env_path, "r", encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()

            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")

            if key and key not in os.environ:
                os.environ[key] = value


@dataclass(frozen=True)
class Settings:
    smtp_host: str
    smtp_port: int
    sender_email: str
    sender_password: str
    resume_path: str
    email_subject: str
    delay_min: int
    delay_max: int
    db_host: str
    db_port: int
    db_user: str
    db_password: str
    db_name: str

    @staticmethod
    def from_env() -> "Settings":
        load_env_file()

        return Settings(
            smtp_host=os.environ.get("SMTP_HOST", "smtp.gmail.com"),
            smtp_port=int(os.environ.get("SMTP_PORT", "587")),
            sender_email=os.environ.get("EMAIL_ADDRESS", ""),
            sender_password=os.environ.get("EMAIL_PASSWORD", ""),
            resume_path=os.environ.get("RESUME_PATH", "resume.pdf"),
            email_subject=os.environ.get("EMAIL_SUBJECT", "Application for Data Engineer Role"),
            delay_min=int(os.environ.get("DELAY_MIN", "2")),
            delay_max=int(os.environ.get("DELAY_MAX", "5")),
            db_host=os.environ.get("DB_HOST", "127.0.0.1"),
            db_port=int(os.environ.get("DB_PORT", "3306")),
            db_user=os.environ.get("DB_USER", "root"),
            db_password=os.environ.get("DB_PASSWORD", ""),
            db_name=os.environ.get("DB_NAME", "cold_mailer"),
        )

    def validate(self) -> None:
        if not self.sender_email or not self.sender_password:
            raise EnvironmentError(
                "Missing credentials. Set EMAIL_ADDRESS and EMAIL_PASSWORD in .env."
            )

        if self.delay_min > self.delay_max:
            raise ValueError("Invalid delay range: DELAY_MIN cannot be greater than DELAY_MAX.")

        if not self.db_host or not self.db_user or not self.db_name:
            raise EnvironmentError(
                "Missing database settings. Set DB_HOST, DB_USER, DB_PASSWORD, and DB_NAME in .env."
            )
