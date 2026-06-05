import hashlib
import re
from typing import Dict, Optional, Tuple

from core.db import get_connection


EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def validate_signup(name: str, email: str, password: str) -> Optional[str]:
    if len(name.strip()) < 2:
        return "Name must be at least 2 characters."
    if not EMAIL_REGEX.match(email.strip()):
        return "Enter a valid email address."
    if len(password) < 8:
        return "Password must be at least 8 characters."
    return None


def create_user(name: str, email: str, password: str, company: str = "") -> Tuple[bool, str]:
    validation_error = validate_signup(name, email, password)
    if validation_error:
        return False, validation_error

    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO users (name, email, password_hash, company)
                VALUES (?, ?, ?, ?)
                """,
                (name.strip(), email.strip().lower(), hash_password(password), company.strip()),
            )
            conn.commit()
        return True, "Account created successfully. You can login now."
    except Exception:
        return False, "This email is already registered."


def authenticate_user(email: str, password: str) -> Tuple[bool, str, Optional[Dict]]:
    with get_connection() as conn:
        user = conn.execute(
            """
            SELECT id, name, email, company, password_hash, created_at
            FROM users
            WHERE email = ?
            """,
            (email.strip().lower(),),
        ).fetchone()
    if not user or user["password_hash"] != hash_password(password):
        return False, "Invalid email or password.", None
    return (
        True,
        "Login successful.",
        {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "company": user["company"] or "",
            "created_at": user["created_at"],
        },
    )

