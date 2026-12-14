"""Teacher credential storage and authentication helpers."""

import argparse
import getpass
import hashlib
import hmac
import json
import os
import secrets
from pathlib import Path
from typing import Any


PASSWORD_ITERATIONS = 310_000
MIN_PASSWORD_LENGTH = 12
DEFAULT_TEACHERS_FILE = Path(__file__).resolve().parent.parent / "teachers.json"


def teachers_file() -> Path:
    return Path(os.getenv("TEACHERS_FILE", DEFAULT_TEACHERS_FILE))


def load_teachers() -> dict[str, Any]:
    path = teachers_file()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Teacher credential file is invalid JSON: {path}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("teachers"), dict):
        raise RuntimeError(f"Teacher credential file has an invalid format: {path}")
    return data["teachers"]


def hash_password(password: str, salt: bytes | None = None) -> dict[str, str | int]:
    salt = salt or secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    return {
        "salt": salt.hex(),
        "password_hash": password_hash.hex(),
        "iterations": PASSWORD_ITERATIONS,
    }


def authenticate_teacher(username: str, password: str) -> str | None:
    record = load_teachers().get(username.strip().casefold())
    if not isinstance(record, dict):
        return None

    try:
        salt = bytes.fromhex(record["salt"])
        expected_hash = bytes.fromhex(record["password_hash"])
        iterations = int(record["iterations"])
        stored_username = record["username"]
        actual_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, iterations
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError("Teacher credential record is invalid") from exc

    if not hmac.compare_digest(actual_hash, expected_hash):
        return None
    return stored_username


def teacher_exists(username: str) -> bool:
    return username.strip().casefold() in load_teachers()


def add_teacher(username: str, password: str) -> None:
    username = username.strip()
    if not username:
        raise ValueError("Username cannot be empty")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters long"
        )

    teachers = load_teachers()
    key = username.casefold()
    if key in teachers:
        raise ValueError(f"Teacher {username!r} already exists")

    teachers[key] = {"username": username, **hash_password(password)}
    path = teachers_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps({"teachers": teachers}, indent=2) + "\n", encoding="utf-8"
    )
    os.chmod(temporary_path, 0o600)
    temporary_path.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage local teacher credentials.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    add_parser = subparsers.add_parser("add-teacher", help="Add a teacher account")
    add_parser.add_argument("username")
    args = parser.parse_args()

    password = getpass.getpass("Teacher password (12+ characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        parser.error("Passwords do not match")
    try:
        add_teacher(args.username, password)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"Added teacher {args.username.strip()!r}.")


if __name__ == "__main__":
    main()
