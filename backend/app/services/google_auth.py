"""Verification of Google Sign-In ID tokens (Google Identity Services).

The browser receives a signed JWT ("credential") from Google. We verify its signature
against Google's public keys, its audience (our client ID), issuer and expiry, and
only trust the email if Google says it is verified.
"""
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from ..utils.errors import ApiError

_transport = google_requests.Request()  # caches Google's public certificates
ISSUERS = {"accounts.google.com", "https://accounts.google.com"}


def verify_google_credential(credential: str, client_id: str) -> dict:
    """Return {sub, email, name, picture} for a valid token, else raise ApiError."""
    if not client_id:
        raise ApiError("Google sign-in is not configured on this server.", 503, "google_disabled")
    if not isinstance(credential, str) or len(credential) < 20:
        raise ApiError("Missing Google credential.", 400, "invalid_google_token")
    try:
        info = id_token.verify_oauth2_token(credential, _transport, client_id, clock_skew_in_seconds=10)
    except ValueError:
        raise ApiError("Google sign-in failed: the token is invalid or expired.", 401, "invalid_google_token")
    except Exception:
        raise ApiError("Could not contact Google to verify the sign-in. Try again.", 502, "google_unreachable")

    if info.get("iss") not in ISSUERS:
        raise ApiError("Google sign-in failed: wrong token issuer.", 401, "invalid_google_token")
    if not info.get("email") or not info.get("email_verified"):
        raise ApiError("Your Google account email is not verified.", 401, "email_not_verified")
    return {
        "sub": info["sub"],
        "email": info["email"].lower(),
        "name": info.get("name") or info["email"].split("@")[0],
        "picture": info.get("picture"),
    }
