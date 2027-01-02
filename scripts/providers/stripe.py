"""
Stripe payment provider built on the Checkout Session API.
Author: Cavin Otieno
Description: Creates hosted Checkout Sessions and verifies the signature of
             the Stripe webhook callbacks.
"""

import hashlib
import hmac
import json
import logging
import time
import uuid
from typing import Any, Dict, List, Mapping, Optional, Set, Tuple

import requests

from scripts.providers.base import (
    SIMULATION_PROVIDER,
    STATUS_COMPLETED,
    STATUS_FAILED,
    STATUS_PENDING,
    PaymentProvider,
    PaymentRequest,
    ProviderResult,
    WebhookEvent,
    fx_rate,
    kes_to_usd,
    redact,
)

logger = logging.getLogger(__name__)

#: Base URL of the Stripe API.
API_BASE_URL = "https://api.stripe.com"

#: Endpoint that creates a Checkout Session.
CHECKOUT_SESSIONS_URL = f"{API_BASE_URL}/v1/checkout/sessions"

#: Currency used when the environment does not configure one.
DEFAULT_CURRENCY = "usd"

#: Seconds a provider call may take before it is abandoned.
REQUEST_TIMEOUT = 30

#: Seconds a webhook time stamp may differ from the current time.
SIGNATURE_TOLERANCE = 300


def verify_signature(
    payload: Any,
    signature_header: str,
    secret: str,
    tolerance: int = SIGNATURE_TOLERANCE,
    now: Optional[float] = None,
) -> bool:
    """
    Verify a Stripe-Signature header against a payload.

    Args:
        payload: The raw request body
        signature_header: The value of the Stripe-Signature header
        secret: The webhook signing secret
        tolerance: Seconds the time stamp may differ from the current time
        now: The current time, the system clock when omitted

    Returns:
        True when the signature is valid
    """
    if not signature_header or not secret:
        return False

    timestamp = None
    signatures: List[str] = []
    for part in str(signature_header).split(","):
        part = part.strip()
        if not part or "=" not in part:
            continue
        key, _, value = part.partition("=")
        if key == "t":
            timestamp = value
        elif key == "v1":
            signatures.append(value)

    if timestamp is None or not signatures:
        return False

    try:
        signed_at = int(timestamp)
    except ValueError:
        return False

    current = time.time() if now is None else now
    if abs(current - signed_at) > tolerance:
        return False

    if isinstance(payload, str):
        body = payload.encode("utf-8")
    elif isinstance(payload, (bytes, bytearray)):
        body = bytes(payload)
    else:
        body = str(payload or "").encode("utf-8")

    expected = hmac.new(
        secret.encode("utf-8"),
        f"{timestamp}.".encode("utf-8") + body,
        hashlib.sha256,
    ).hexdigest()

    return any(hmac.compare_digest(expected, signature) for signature in signatures)


def _as_dict(body: Any) -> Dict[str, Any]:
    """Return the callback body as a dictionary."""
    if isinstance(body, dict):
        return body
    if isinstance(body, (bytes, bytearray)):
        body = body.decode("utf-8", "replace")
    if isinstance(body, str):
        try:
            parsed = json.loads(body)
        except ValueError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def _header(headers: Mapping[str, str], name: str) -> str:
    """Read a header without caring about the case of its name."""
    if not headers:
        return ""
    lowered = {str(key).lower(): value for key, value in headers.items()}
    return str(lowered.get(name.lower()) or "")


class StripeProvider(PaymentProvider):
    """Stripe Checkout Session provider."""

    name = "stripe"
    method = "credit_card"
    known_references: Set[str] = set()

    def __init__(self, env: Optional[Mapping[str, str]] = None) -> None:
        super().__init__(env)

    def required_variables(self) -> List[str]:
        """Return the Stripe variables that must be present."""
        return ["STRIPE_API_KEY", "STRIPE_WEBHOOK_SECRET"]

    def secret_values(self) -> List[str]:
        """Return the Stripe secrets that must never be echoed back."""
        return [
            self.get_env("STRIPE_API_KEY"),
            self.get_env("STRIPE_WEBHOOK_SECRET"),
        ]

    def currency(self) -> str:
        """Return the currency the session is charged in."""
        return (self.get_env("STRIPE_CURRENCY") or DEFAULT_CURRENCY).lower()

    def resolve_urls(
        self, request: PaymentRequest
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        Resolve the success and cancel URLs of a Checkout Session.

        Args:
            request: The payment request

        Returns:
            The success and cancel URL, None when it cannot be resolved
        """
        success_url = request.return_url or self.get_env("PAYMENT_RETURN_BASE_URL")
        cancel_url = request.cancel_url or self.get_env("PAYMENT_CANCEL_BASE_URL")
        return (success_url or None, cancel_url or None)

    def initiate(self, request: PaymentRequest) -> ProviderResult:
        """
        Create a hosted Checkout Session for the booking.

        Args:
            request: The payment request

        Returns:
            The provider result
        """
        if not self.is_configured():
            session_id = f"pi_{uuid.uuid4().hex[:24]}"
            self.register_reference(session_id)
            return self.simulation_result(
                message=(
                    "Stripe credentials are not configured, so the payment was "
                    "simulated. Configure the Stripe variables to charge the "
                    "guest card for real."
                ),
                instructions={
                    "step1": "Card details verified",
                    "step2": "Payment authorized",
                    "step3": "Funds captured",
                },
                transaction_updates={
                    "payment_intent_id": session_id,
                    "checkout_session_id": session_id,
                    "provider_reference": session_id,
                    "provider": SIMULATION_PROVIDER,
                    "live": False,
                    "status": "processing",
                    "metadata": {"stripe_currency": self.currency()},
                },
            )

        rate = fx_rate(self.env)
        amount_usd = kes_to_usd(request.amount, rate, self.env)
        success_url, cancel_url = self.resolve_urls(request)
        booking_reference = request.booking_reference or request.booking_id

        data = {
            "mode": "payment",
            "customer_email": str(request.customer_info.get("email") or ""),
            "client_reference_id": str(request.booking_id),
            "metadata[booking_id]": str(request.booking_id),
            "line_items[0][price_data][currency]": self.currency(),
            "line_items[0][price_data][unit_amount]": int(round(amount_usd * 100)),
            "line_items[0][price_data][product_data][name]": (
                f"Sarova Hilltop Hotel booking {booking_reference}"
            ),
            "line_items[0][quantity]": 1,
        }
        if success_url:
            data["success_url"] = success_url
        if cancel_url:
            data["cancel_url"] = cancel_url

        headers = {
            "Authorization": f"Bearer {self.get_env('STRIPE_API_KEY')}",
            "Content-Type": "application/x-www-form-urlencoded",
        }

        try:
            response = requests.post(
                CHECKOUT_SESSIONS_URL,
                data=data,
                headers=headers,
                timeout=REQUEST_TIMEOUT,
            )
            payload = response.json()
        except Exception as exc:
            logger.error(
                "Stripe checkout session failed: %s",
                redact(str(exc), self.secret_values()),
            )
            return self.error_result(f"Failed to process credit card payment: {exc}")

        session_id = str(payload.get("id") or "")
        if not session_id:
            message = str(payload.get("error", {}).get("message") or "")
            detail = message or "Stripe did not return a checkout session"
            return self.error_result(f"Failed to process credit card payment: {detail}")

        checkout_url = str(payload.get("url") or "")
        logger.info(
            "Stripe checkout session created for booking %s", request.booking_id
        )

        return ProviderResult(
            success=True,
            message="Credit card payment processed successfully!",
            instructions={
                "step1": "Card details verified",
                "step2": "Payment authorized",
                "step3": "Funds captured",
            },
            redirect_url=checkout_url,
            provider=self.name,
            live=True,
            transaction_updates={
                "payment_intent_id": session_id,
                "checkout_session_id": session_id,
                "provider_reference": session_id,
                "provider": self.name,
                "live": True,
                "status": "processing",
                "amount_usd": amount_usd,
                "fx_rate": rate,
                "metadata": {
                    "stripe_currency": self.currency(),
                    "stripe_checkout_url": checkout_url,
                },
            },
        )

    def verify_webhook(self, headers: Mapping[str, str], body: Any) -> bool:
        """
        Verify the signature carried by a Stripe callback.

        Args:
            headers: The callback headers
            body: The raw callback body

        Returns:
            True when the signature is valid and recent
        """
        return verify_signature(
            body,
            _header(headers, "stripe-signature"),
            self.get_env("STRIPE_WEBHOOK_SECRET"),
        )

    def parse_webhook(self, body: Any) -> WebhookEvent:
        """
        Turn a Stripe callback into a status event.

        Args:
            body: The callback body

        Returns:
            The webhook event
        """
        data = _as_dict(body)
        event_type = str(data.get("type") or "")
        obj = data.get("data", {}).get("object", {}) or {}

        if event_type in (
            "checkout.session.completed",
            "checkout.session.async_payment_succeeded",
        ):
            paid = str(obj.get("payment_status") or "") in (
                "paid",
                "no_payment_required",
            )
            status = STATUS_COMPLETED if paid else STATUS_PENDING
        elif event_type in (
            "checkout.session.expired",
            "checkout.session.async_payment_failed",
        ):
            status = STATUS_FAILED
        else:
            status = STATUS_PENDING

        try:
            amount = float(obj.get("amount_total") or 0) / 100
        except (TypeError, ValueError):
            amount = 0.0

        session_id = str(obj.get("id") or "")
        return WebhookEvent(
            reference=session_id,
            status=status,
            amount=amount,
            receipt_number=str(obj.get("payment_intent") or session_id),
            raw=data,
        )
