import hashlib
import hmac
import re
import secrets


class UserError(Exception):
    """Only safe, locally authored messages may be displayed to the user."""


def authorized(value, password):
    return hmac.compare_digest(value.encode(), password.encode())


def clear_session(state):
    state.clear()
    state["epoch"] = secrets.token_hex(8)


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


def clean(text):
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text).strip()


def contains(text, quote):
    return bool(quote.strip()) and " ".join(quote.split()) in " ".join(text.split())


def safe_cell(value):
    return (
        "'" + value
        if value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠"))
        else value
    )
