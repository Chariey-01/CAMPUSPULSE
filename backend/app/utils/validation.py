import re
from urllib.parse import urlparse

from flask import request

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,50}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ALLOWED_VISIT_STATUSES = {"Planned", "Visited", "Cancelled"}


def json_payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


def require_json():
    data = json_payload()
    if data is None:
        return None, ({"error": "JSON object body is required"}, 400)
    return data, None


def clean_str(value, max_length=None):
    if value is None:
        return None
    if not isinstance(value, str):
        return None
    text = value.strip()
    if max_length is not None and len(text) > max_length:
        return None
    return text


def validate_username(username):
    username = clean_str(username, 50)
    if not username or not USERNAME_RE.match(username):
        return None, "username must be 3-50 characters and use only letters, numbers, or underscores"
    return username, None


def validate_email(email):
    email = clean_str(email, 100)
    if not email or not EMAIL_RE.match(email):
        return None, "a valid email is required"
    return email.lower(), None


def validate_password(password):
    if not isinstance(password, str) or len(password) < 8:
        return "password must be at least 8 characters"
    if len(password) > 128:
        return "password must be at most 128 characters"
    return None


def validate_https_url(value, field_name):
    if value in (None, ""):
        return None, None
    if not isinstance(value, str):
        return None, f"{field_name} must be an https URL"
    text = value.strip()
    parsed = urlparse(text)
    if parsed.scheme != "https" or not parsed.netloc:
        return None, f"{field_name} must be an https URL"
    if len(text) > 500:
        return None, f"{field_name} is too long"
    return text, None


def parse_rating(rating):
    if isinstance(rating, bool) or rating is None:
        return None
    if isinstance(rating, int):
        value = rating
    elif isinstance(rating, str) and rating.strip().isdigit():
        value = int(rating.strip())
    else:
        return None
    if 1 <= value <= 5:
        return value
    return None
