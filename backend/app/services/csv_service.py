import re
from io import BytesIO

import pandas as pd


COLUMN_ALIASES = {
    "candidate_name": "name",
    "fullname": "name",
    "full_name": "name",
    "email_address": "email",
    "mobile": "phone",
    "contact": "phone",
    "experience_years": "experience",
    "technical_skills": "skills",
}


def normalize_column_name(value: object) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "_", str(value).strip().lower())
    return normalized.strip("_")


def map_columns(columns: pd.Index) -> dict[str, str]:
    mapped: dict[str, str] = {}
    for column in columns:
        normalized = normalize_column_name(column)
        mapped[str(column)] = COLUMN_ALIASES.get(normalized, normalized)
    return mapped


def normalize_name(value: object) -> str:
    if pd.isna(value):
        return ""
    return " ".join(str(value).strip().split()).title()


def normalize_email(value: object) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip().lower()


def normalize_phone(value: object) -> str:
    if pd.isna(value):
        return ""

    raw = str(value).strip()
    digits = re.sub(r"\D", "", raw)
    if not digits:
        return ""

    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    if len(digits) == 11 and digits.startswith("1"):
        return f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
    if raw.startswith("+"):
        return f"+{digits}"
    return digits


def normalize_skills(value: object) -> str:
    if pd.isna(value):
        return ""

    parts = re.split(r"[,;|]", str(value))
    unique: list[str] = []
    seen: set[str] = set()
    for part in parts:
        skill = " ".join(part.strip().split())
        key = skill.lower()
        if skill and key not in seen:
            seen.add(key)
            unique.append(skill)
    return ", ".join(unique)


def parse_experience(value: object) -> float | None:
    if pd.isna(value) or str(value).strip() == "":
        return None
    try:
        experience = float(str(value).strip().replace("years", "").strip())
        return experience if experience >= 0 else None
    except (TypeError, ValueError):
        return None


def read_csv_preview(content: bytes) -> pd.DataFrame:
    if len(content) > 10 * 1024 * 1024:
        raise ValueError("CSV file is too large. Maximum size is 10 MB.")

    try:
        return pd.read_csv(BytesIO(content))
    except Exception as exc:
        raise ValueError("The uploaded file could not be parsed as CSV.") from exc
