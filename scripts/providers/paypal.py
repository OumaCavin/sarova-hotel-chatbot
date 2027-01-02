"""
PayPal payment provider built on the Orders v2 API.
Author: Cavin Otieno
Description: Implements the OAuth handshake, order creation, order capture and
             the webhook signature verification.
"""

import json
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Mapping, Optional, Set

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
    basic_auth_header,
    fx_rate,
    kes_to_usd,
    redact,
)

logger = logging.getLogger(__name__)

#: PayPal sandbox host.
SANDBOX_BASE_URL = "https://api-m.sandbox.paypal.com"

#: PayPal production host.
LIVE_BASE_URL = "https://api-m.paypal.com"

#: Currency used when the environment does not configure one.
DEFAULT_CURRENCY = "USD"

#: Brand shown on the PayPal approval page.
BRAND_NAME = "Sarova Hilltop Hotel"

#: Seconds a provider call may take before it is abandoned.
REQUEST_TIMEOUT = 30


def find_approve_link(order: Mapping[str, Any]) -> str:
    """
    Find the approval link of a PayPal order.

    Args:
        order: The order response returned by PayPal

    Returns:
        The href of the link whose rel is "approve", an empty string when the
        order carries no approval link
    """
    for link in order.get("links", []) or []:
        if isinstance(link, Mapping) and link.get("rel") == "approve":
            return str(link.get("href") or "")
    return ""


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


class PayPalProvider(PaymentProvider):
    """PayPal Orders v2 provider."""

    name = "paypal"
    method = "paypal"
    known_references: Set[str] = set()

    def __init__(self, env: Optional[Mapping[str, str]] = None) -> None:
        super().__init__(env)
        mode = self.get_env("PAYPAL_MODE", "sandbox").lower()
        self.base_url = LIVE_BASE_URL if mode == "live" else SANDBOX_BASE_URL

    def required_variables(self) -> List[str]:
        """Return the PayPal variables that must be present."""
        return ["PAYPAL_CLIENT_ID", "PAYPAL_CLIENT_SECRET"]

    def secret_values(self) -> List[str]:
        """Return the PayPal secrets that must never be echoed back."""
        return [
            self.get_env("PAYPAL_CLIENT_SECRET"),
            self.get_env("PAYPAL_CLIENT_ID"),
        ]

    def currency(self) -> str:
        """Return the currency the order is charged in."""
        return (self.get_env("PAYPAL_CURRENCY") or DEFAULT_CURRENCY).upper()

    def get_access_token(self) -> str:
        """
        Request a PayPal OAuth access token.

        Returns:
            The access token

        Raises:
            RuntimeError: When PayPal does not return a token
        """
        response = requests.post(
            f"{self.base_url}/v1/oauth2/token",
            data={"grant_type": "client_credentials"},
            headers={
                "Authorization": basic_auth_header(
                    self.get_env("PAYPAL_CLIENT_ID"),
                    self.get_env("PAYPAL_CLIENT_SECRET"),
                ),
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=REQUEST_TIMEOUT,
        )
        data = response.json()
        token = str(data.get("access_token") or "")
        if not token:
            raise RuntimeError("PayPal did not return an access token")
        return token

    def initiate(self, request: PaymentRequest) -> ProviderResult:
        """
        Create a PayPal order and return the approval link.

        Args:
            request: The payment request

        Returns:
            The provider result
        """
        if not self.is_configured():
            order_id = (
                f"ORDER-{datetime.now().strftime('%Y%m%d%H%M%S')}-"
                f"{uuid.uuid4().hex[:8].upper()}"
            )
            self.register_reference(order_id)
            return self.simulation_result(
                message=(
                    "PayPal credentials are not configured, so the payment was "
                    "simulated. Configure the PayPal variables to charge the "
                    "guest account for real."
                ),
                instructions={
                    "step1": "Redirecting to PayPal",
                    "step2": "Login to your PayPal account",
                    "step3": "Review and confirm payment",
                    "step4": "Automatic return after confirmation",
                },
                transaction_updates={
                    "paypal_order_id": order_id,
                    "provider_reference": order_id,
                    "provider": SIMULATION_PROVIDER,
                    "live": False,
                    "status": "processing",
                    "metadata": {
                        "paypal_currency": self.currency(),
                        "return_url": request.return_url,
                        "cancel_url": request.cancel_url,
                    },
                },
            )

        rate = fx_rate(self.env)
        amount_usd = kes_to_usd(request.amount, rate, self.env)
        application_context: Dict[str, str] = {"brand_name": BRAND_NAME}
        if request.return_url:
            application_context["return_url"] = request.return_url
        if request.cancel_url:
            application_context["cancel_url"] = request.cancel_url

        payload = {
            "intent": "CAPTURE",
            "purchase_units": [
                {
                    "amount": {
                        "currency_code": self.currency(),
                        "value": f"{amount_usd:.2f}",
                    }
                }
            ],
            "application_context": application_context,
        }
        try:
            headers = {
                "Authorization": f"Bearer {self.get_access_token()}",
                "Content-Type": "application/json",
            }
            response = requests.post(
                f"{self.base_url}/v2/checkout/orders",
                json=payload,
                headers=headers,
                timeout=REQUEST_TIMEOUT,
            )
            order = response.json()
        except Exception as exc:
            logger.error(
                "PayPal order creation failed: %s",
                redact(str(exc), self.secret_values()),
            )
            return self.error_result(f"Failed to initiate PayPal payment: {exc}")

        order_id = str(order.get("id") or "")
        if not order_id:
            detail = str(order.get("message") or "PayPal did not return an order id")
            return self.error_result(f"Failed to initiate PayPal payment: {detail}")

        approve_url = find_approve_link(order)
        logger.info("PayPal order created for booking %s", request.booking_id)

        return ProviderResult(
            success=True,
            message="PayPal payment initiated. Redirecting to PayPal...",
            instructions={
                "step1": "Redirecting to PayPal",
                "step2": "Login to your PayPal account",
                "step3": "Review and confirm payment",
                "step4": "Automatic return after confirmation",
            },
            redirect_url=approve_url,
            provider=self.name,
            live=True,
            transaction_updates={
                "paypal_order_id": order_id,
                "provider_reference": order_id,
                "provider": self.name,
                "live": True,
                "status": "processing",
                "amount_usd": amount_usd,
                "fx_rate": rate,
                "metadata": {
                    "paypal_currency": self.currency(),
                    "paypal_checkout_url": approve_url,
                    "return_url": request.return_url,
                    "cancel_url": request.cancel_url,
                },
            },
        )

    def capture(self, order_id: str) -> Dict[str, Any]:
        """
        Capture an approved PayPal order.

        Args:
            order_id: The PayPal order id

        Returns:
            A dictionary with the success flag, the status and the capture id
        """
        if not self.is_configured():
            return {
                "success": False,
                "status": "pending",
                "message": "PayPal is not configured, the order cannot be captured",
            }

        try:
            response = requests.post(
                f"{self.base_url}/v2/checkout/orders/{order_id}/capture",
                json={},
                headers={
                    "Authorization": f"Bearer {self.get_access_token()}",
                    "Content-Type": "application/json",
                },
                timeout=REQUEST_TIMEOUT,
            )
            payload = response.json()
        except Exception as exc:
            logger.error(
                "PayPal capture failed: %s", redact(str(exc), self.secret_values())
            )
            return {
                "success": False,
                "status": "pending",
                "message": f"Failed to execute PayPal payment: {exc}",
            }

        capture_id = ""
        for unit in payload.get("purchase_units", []) or []:
            for capture in unit.get("payments", {}).get("captures", []) or []:
                capture_id = str(capture.get("id") or capture_id)
                break

        order_status = str(payload.get("status") or "").upper()
        completed = order_status == "COMPLETED" or bool(capture_id)
        return {
            "success": completed,
            "status": STATUS_COMPLETED if completed else STATUS_PENDING,
            "capture_id": capture_id,
            "amount": self._captured_amount(payload),
            "message": (
                "PayPal payment completed successfully!"
                if completed
                else str(payload.get("message") or "PayPal did not complete the order")
            ),
        }

    @staticmethod
    def _captured_amount(payload: Mapping[str, Any]) -> float:
        """Return the amount PayPal reported for a captured order."""
        for unit in payload.get("purchase_units", []) or []:
            for capture in unit.get("payments", {}).get("captures", []) or []:
                amount = capture.get("amount", {}) or {}
                try:
                    return float(amount.get("value") or 0)
                except (TypeError, ValueError):
                    return 0.0
        return 0.0

    def verify_webhook(self, headers: Mapping[str, str], body: Any) -> bool:
        """
        Confirm a callback with the PayPal verification endpoint.

        Args:
            headers: The callback headers
            body: The callback body

        Returns:
            True when PayPal reports the signature as valid
        """
        if not self.is_configured():
            return False

        payload = {
            "auth_algo": _header(headers, "paypal-auth-algo"),
            "cert_url": _header(headers, "paypal-cert-url"),
            "transmission_id": _header(headers, "paypal-transmission-id"),
            "transmission_sig": _header(headers, "paypal-transmission-sig"),
            "webhook_id": _header(headers, "paypal-webhook-id"),
            "webhook_event": _as_dict(body),
        }

        try:
            response = requests.post(
                f"{self.base_url}/v1/notifications/verify-webhook-signature",
                json=payload,
                headers={
                    "Authorization": f"Bearer {self.get_access_token()}",
                    "Content-Type": "application/json",
                },
                timeout=REQUEST_TIMEOUT,
            )
            data = response.json()
        except Exception as exc:
            logger.error(
                "PayPal webhook verification failed: %s",
                redact(str(exc), self.secret_values()),
            )
            return False

        return str(data.get("verification_status") or "").upper() == "SUCCESS"

    def parse_webhook(self, body: Any) -> WebhookEvent:
        """
        Turn a PayPal callback into a status event.

        Args:
            body: The callback body

        Returns:
            The webhook event
        """
        data = _as_dict(body)
        event_type = str(data.get("event_type") or "")
        resource = data.get("resource", {}) or {}

        if event_type == "PAYMENT.CAPTURE.COMPLETED":
            status = STATUS_COMPLETED
        elif event_type in (
            "PAYMENT.CAPTURE.DENIED",
            "PAYMENT.CAPTURE.DECLINED",
            "PAYMENT.CAPTURE.REFUNDED",
        ):
            status = STATUS_FAILED
        else:
            status = STATUS_PENDING

        related = resource.get("supplementary_data", {}) or {}
        order_id = str(related.get("related_ids", {}).get("order_id") or "")
        resource_id = str(resource.get("id") or "")

        try:
            amount = float(resource.get("amount", {}).get("value") or 0)
        except (TypeError, ValueError):
            amount = 0.0

        return WebhookEvent(
            reference=order_id or resource_id,
            status=status,
            amount=amount,
            receipt_number=resource_id,
            raw=data,
        )
