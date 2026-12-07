"""FedaPay integration: pack catalog, checkout creation via the FedaPay REST API, and webhook signature checks."""

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import get_settings

FEDAPAY_SANDBOX_BASE_URL = "https://sandbox-api.fedapay.com/v1"
FEDAPAY_LIVE_BASE_URL = "https://api.fedapay.com/v1"
CURRENCY = "XOF"
# Max age of a webhook signature timestamp, to block replays.
WEBHOOK_TOLERANCE_SECONDS = 300


@dataclass(frozen=True)
class Pack:
    """A purchasable pack. amount is in whole FCFA (XOF)."""

    code: str
    name: str
    amount: int
    event_pass: bool = False
    candidate_credits: int = 0


PACKS: dict[str, Pack] = {
    "event_pass": Pack(code="event_pass", name="Event Pass", amount=150_000, event_pass=True),
    "volume_20": Pack(code="volume_20", name="Volume 20 pack", amount=25_000, candidate_credits=20),
}


class FedaPayError(Exception):
    """Raised when FedaPay returns an error or cannot be reached."""


def get_pack(pack_code: str) -> Pack | None:
    """Return the pack for a code, or None if unknown."""
    return PACKS.get(pack_code)


def new_reference() -> str:
    """Generate a unique merchant reference for a checkout."""
    return f"JM-{secrets.token_hex(8).upper()}"


def _base_url() -> str:
    settings = get_settings()
    return FEDAPAY_LIVE_BASE_URL if settings.fedapay_environment == "live" else FEDAPAY_SANDBOX_BASE_URL


def _headers() -> dict[str, str]:
    secret = get_settings().fedapay_secret_key
    if not secret:
        raise FedaPayError("FEDAPAY_SECRET_KEY is not configured.")
    return {"Authorization": f"Bearer {secret}", "Content-Type": "application/json", "Accept": "application/json"}


async def create_transaction(
    *,
    pack: Pack,
    reference: str,
    customer_email: str,
    customer_name: str,
    callback_url: str,
) -> dict[str, Any]:
    """Create a FedaPay transaction and return its payload (contains id and status)."""
    first, _, last = customer_name.strip().partition(" ")
    body = {
        "description": f"{pack.name} ({reference})",
        "amount": pack.amount,
        "currency": {"iso": CURRENCY},
        "callback_url": callback_url,
        "merchant_reference": reference,
        "customer": {
            "firstname": first or "Client",
            "lastname": last or "JuryMind",
            "email": customer_email,
        },
    }
    async with httpx.AsyncClient(base_url=_base_url(), timeout=20.0) as client:
        response = await client.post("/transactions", json=body, headers=_headers())
    if response.status_code >= 400:
        raise FedaPayError(f"FedaPay rejected the transaction ({response.status_code}): {response.text[:300]}")
    data = response.json()
    transaction = data.get("v1/transaction") or data.get("transaction") or data
    if not transaction.get("id"):
        raise FedaPayError("FedaPay response did not include a transaction id.")
    return transaction


async def create_checkout_token(transaction_id: int | str) -> dict[str, Any]:
    """Generate a payment token and hosted checkout URL for an existing transaction."""
    async with httpx.AsyncClient(base_url=_base_url(), timeout=20.0) as client:
        response = await client.post(f"/transactions/{transaction_id}/token", headers=_headers())
    if response.status_code >= 400:
        raise FedaPayError(f"FedaPay token request failed ({response.status_code}): {response.text[:300]}")
    data = response.json()
    if not data.get("url"):
        raise FedaPayError("FedaPay response did not include a checkout url.")
    return {"token": data.get("token"), "url": data["url"]}


async def fetch_transaction(transaction_id: int | str) -> dict[str, Any]:
    """Fetch the current state of a FedaPay transaction (used to confirm status, not trusting webhook bodies alone)."""
    async with httpx.AsyncClient(base_url=_base_url(), timeout=20.0) as client:
        response = await client.get(f"/transactions/{transaction_id}", headers=_headers())
    if response.status_code >= 400:
        raise FedaPayError(f"FedaPay lookup failed ({response.status_code}): {response.text[:300]}")
    data = response.json()
    return data.get("v1/transaction") or data.get("transaction") or data


def verify_webhook_signature(raw_body: bytes, signature_header: str | None, now: float | None = None) -> bool:
    """Verify an X-FEDAPAY-SIGNATURE header of the form 't=<unix>,s=<hex hmac>'.

    The HMAC-SHA256 is computed with fedapay_webhook_secret over '<t>.<raw body>'.
    Returns False when the secret is missing, the header is malformed, the timestamp is outside
    the tolerance window, or the signature does not match (constant-time compare).
    """
    secret = get_settings().fedapay_webhook_secret
    if not secret or not signature_header:
        return False
    parts = dict(item.split("=", 1) for item in signature_header.split(",") if "=" in item)
    timestamp = parts.get("t")
    signature = parts.get("s")
    if not timestamp or not signature:
        return False
    try:
        ts = int(timestamp)
    except ValueError:
        return False
    current = time.time() if now is None else now
    if abs(current - ts) > WEBHOOK_TOLERANCE_SECONDS:
        return False
    signed_payload = f"{timestamp}.".encode() + raw_body
    expected = hmac.new(secret.encode(), signed_payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def map_status(fedapay_status: str | None) -> str | None:
    """Map FedaPay transaction status to our stored status. Returns None for unknown or intermediate states."""
    mapping = {
        "approved": "approved",
        "transferred": "approved",
        "declined": "declined",
        "canceled": "canceled",
        "cancelled": "canceled",
        "pending": "pending",
    }
    return mapping.get((fedapay_status or "").lower())
