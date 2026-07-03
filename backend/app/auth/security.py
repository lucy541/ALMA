"""Password hashing and JWT helpers using the Python standard library."""

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from app.config import settings

UTC = timezone.utc  # datetime.UTC alias requires 3.11+; this works everywhere

TOKEN_COOKIE_NAME = "alma_token"
_JWT_ALG = "HS256"
_HASH_ITERS = 210_000


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _HASH_ITERS)
    return f"pbkdf2_sha256${_HASH_ITERS}${_b64encode(salt)}${_b64encode(digest)}"


def verify_password(password: str, hashed: str) -> bool:
    try:
        algo, iter_s, salt_s, digest_s = hashed.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), _b64decode(salt_s), int(iter_s)
        )
        return hmac.compare_digest(_b64encode(digest), digest_s)
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: UUID, email: str) -> str:
    expires = datetime.now(UTC) + timedelta(minutes=settings.jwt_expires_minutes)
    header = {"alg": _JWT_ALG, "typ": "JWT"}
    payload = {"sub": str(user_id), "email": email, "exp": int(expires.timestamp())}
    signing_input = ".".join(
        [
            _b64encode(json.dumps(header, separators=(",", ":")).encode()),
            _b64encode(json.dumps(payload, separators=(",", ":")).encode()),
        ]
    )
    signature = hmac.new(
        settings.jwt_secret.encode(), signing_input.encode(), hashlib.sha256
    ).digest()
    return f"{signing_input}.{_b64encode(signature)}"


def decode_access_token(token: str) -> dict[str, str | int]:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed token.")
    signing_input = ".".join(parts[:2])
    expected = hmac.new(
        settings.jwt_secret.encode(), signing_input.encode(), hashlib.sha256
    ).digest()
    if not hmac.compare_digest(_b64encode(expected), parts[2]):
        raise ValueError("Invalid token signature.")

    header = json.loads(_b64decode(parts[0]))
    payload = json.loads(_b64decode(parts[1]))
    if header.get("alg") != _JWT_ALG or header.get("typ") != "JWT":
        raise ValueError("Unsupported token header.")
    exp = payload.get("exp")
    if not isinstance(exp, int) or exp < int(datetime.now(UTC).timestamp()):
        raise ValueError("Token expired.")
    if not isinstance(payload.get("sub"), str):
        raise ValueError("Token missing subject.")
    return payload
