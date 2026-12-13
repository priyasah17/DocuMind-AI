
import os
import json
import time
import hmac
import hashlib
import secrets
import base64


SESSION_DURATION_SECONDS = 2 * 60 * 60


def get_session_secret() -> bytes:
    """Load the private signing secret from environment variables."""

    secret = os.getenv("DOCUMIND_SESSION_SECRET")

    if not secret or len(secret) < 32:
        raise RuntimeError(
            "DOCUMIND_SESSION_SECRET must contain at least 32 characters."
        )

    return secret.encode("utf-8")


def encode_data(data: bytes) -> str:
    """Encode data using URL-safe Base64."""

    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def decode_data(data: str) -> bytes:
    """Decode URL-safe Base64 data."""

    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_session_token() -> dict:
    """Create a unique anonymous visitor session."""

    now = int(time.time())

    payload = {
        "session_id": secrets.token_urlsafe(24),
        "created_at": now,
        "expires_at": now + SESSION_DURATION_SECONDS,
    }

    payload_bytes = json.dumps(
        payload,
        separators=(",", ":"),
    ).encode("utf-8")

    encoded_payload = encode_data(payload_bytes)

    signature = hmac.new(
        get_session_secret(),
        encoded_payload.encode("utf-8"),
        hashlib.sha256,
    ).digest()

    token = encoded_payload + "." + encode_data(signature)

    return {
        "session_id": payload["session_id"],
        "token": token,
        "expires_at": payload["expires_at"],
    }


def verify_session_token(token: str) -> str:
    """Verify a session token and return its session ID."""

    if not isinstance(token, str) or len(token) > 4096:
        raise ValueError("Invalid session token.")

    try:
        encoded_payload, encoded_signature = token.split(".", 1)

        expected_signature = hmac.new(
            get_session_secret(),
            encoded_payload.encode("utf-8"),
            hashlib.sha256,
        ).digest()

        supplied_signature = decode_data(encoded_signature)

        if not hmac.compare_digest(
            expected_signature,
            supplied_signature,
        ):
            raise ValueError("Invalid session signature.")

        payload = json.loads(decode_data(encoded_payload))

        session_id = payload.get("session_id")
        expires_at = payload.get("expires_at")

        if not isinstance(session_id, str) or not session_id:
            raise ValueError("Invalid session ID.")

        if not isinstance(expires_at, int):
            raise ValueError("Invalid session expiry.")

        if int(time.time()) >= expires_at:
            raise ValueError("Session has expired.")

        return session_id

    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        raise ValueError("Invalid or expired session token.") from None
