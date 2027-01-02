"""
M-Pesa payment provider built on the Safaricom Daraja API.
Author: Cavin Otieno
Description: Implements the Daraja OAuth handshake, the STK push request, the
             callback parsing and the STK push status query.
"""

import base64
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
    PaymentProvider,
    PaymentRequest,
    ProviderResult,
    WebhookEvent,
    basic_auth_header,
    generate_timestamp,
    redact,
)

logger = logging.getLogger(__name__)

#: Daraja sandbox host.
SANDBOX_BASE_URL = "https://sandbox.safaricom.co.ke"

#: Daraja production host.
LIVE_BASE_URL = "https://api.safariscom.co.ke"

#: Transaction type used when the environment does not configure one.
DEFAULT_TRANSACTION_TYPE = "CustomerPayBillOnline"

#: Seconds a provider call may take before it is abandoned.
REQUEST_TIMEOUT = 30


def build_password(shortcode: str, passkey: str, timestamp: str) -> str:
    """
    Build the Daraja password.

    Args:
        shortcode: The paybill or till number
        passkey: The passkey issued in the Daraja portal
        timestamp: The YYYYMMDDHHmmss time stamp

    Returns:
        The base64 encoded password
    """
    return base64.b64encode(f"{shortcode}{passkey}{timestamp}".encode("utf-8")).decode(
        "utf-8"
    )


def normalize_phone(phone: str) -> str:
    """
    Normalise a guest phone number to the 254XXXXXXXXX format.

    Args:
        phone: The phone number as supplied by the guest

    Returns:
        The normalised number, an empty string when it cannot be normalised
    """
    cleaned = "".join(
        character for character in str(phone or "") if character.isdigit()
    )
    if cleaned.startswith("254"):
        return cleaned
    if cleaned.startswith("07") or cleaned.startswith("01"):
        return f"254{cleaned[1:]}"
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


class MpesaProvider(PaymentProvider):
    """Safaricom Daraja STK push provider."""

    name = "mpesa"
    method = "mpesa"

    def __init__(self, env: Optional[Mapping[str, str]] = None) -> None:
        super().__init__(env)
        environment = self.get_env("MPESA_ENVIRONMENT", "sandbox").lower()
        self.base_url = LIVE_BASE_URL if environment == "live" else SANDBOX_BASE_URL

    def required_variables(self) -> List[str]:
        """Return the Daraja variables that must be present."""
        return [
            "MPESA_CONSUMER_KEY",
            "MPESA_CONSUMER_SECRET",
            "MPESA_SHORTCODE",
            "MPESA_PASSKEY",
            "MPESA_CALLBACK_URL",
        ]

    def secret_values(self) -> List[str]:
        """Return the Daraja secrets that must never be echoed back."""
        return [
            self.get_env("MPESA_CONSUMER_SECRET"),
            self.get_env("MPESA_PASSKEY"),
        ]

    def password(self, timestamp: str) -> str:
        """Build the Daraja password for a given time stamp."""
        return build_password(
            self.get_env("MPESA_SHORTCODE"),
            self.get_env("MPESA_PASSKEY"),
            timestamp,
        )

    def get_access_token(self) -> str:
        """
        Request a Daraja OAuth access token.

        Returns:
            The access token

        Raises:
            RuntimeError: When Daraja does not return a token
        """
        url = f"{self.base_url}/oauth/v1/generate"
        headers = {
            "Authorization": basic_auth_header(
                self.get_env("MPESA_CONSUMER_KEY"),
                self.get_env("MPESA_CONSUMER_SECRET"),
            )
        }
        response = requests.get(
            url,
            params={"grant_type": "client_credentials"},
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        data = response.json()
        token = str(data.get("access_token") or "")
        if not token:
            raise RuntimeError("Daraja did not return an access token")
        return token

    def initiate(self, request: PaymentRequest) -> ProviderResult:
        """
        Send an STK push request to the guest phone.

        Args:
            request: The payment request

        Returns:
            The provider result
        """
        phone = normalize_phone(request.payment_details.get("phone", ""))
        if not phone:
            return self.validation_error(
                "Invalid phone number format. Use format: 2547XXXXXXXX"
            )

        if not self.is_configured():
            checkout_request_id = (
                f"ws_CO_{datetime.now().strftime('%Y%m%d%H%M%S')}"
                f"{uuid.uuid4().hex[:6].upper()}"
            )
            self.register_reference(checkout_request_id)
            return self.simulation_result(
                message=(
                    "M-Pesa credentials are not configured, so the payment was "
                    "simulated. Configure the Daraja variables to charge the "
                    "guest phone for real."
                ),
                instructions={
                    "step1": "Check your phone for the M-Pesa prompt",
                    "step2": "Enter your M-Pesa PIN",
                    "step3": "Confirm payment amount",
                    "step4": "Wait for confirmation SMS",
                },
                transaction_updates={
                    "checkout_request_id": checkout_request_id,
                    "merchant_request_id": f"MR_{checkout_request_id}",
                    "provider_reference": checkout_request_id,
                    "provider": SIMULATION_PROVIDER,
                    "live": False,
                    "status": "processing",
                    "metadata": {"phone": phone},
                },
            )

        shortcode = self.get_env("MPESA_SHORTCODE")
        party_b = self.get_env("MPESA_PARTY_B") or shortcode
        transaction_type = (
            self.get_env("MPESA_TRANSACTION_TYPE") or DEFAULT_TRANSACTION_TYPE
        )
        timestamp = generate_timestamp()
        payload = {
            "BusinessShortCode": shortcode,
            "Password": self.password(timestamp),
            "Timestamp": timestamp,
            "TransactionType": transaction_type,
            "Amount": int(round(float(request.amount))),
            "PartyA": phone,
            "PartyB": party_b,
            "PhoneNumber": phone,
            "CallBackURL": self.get_env("MPESA_CALLBACK_URL"),
        }
        try:
            headers = {
                "Authorization": f"Bearer {self.get_access_token()}",
                "Content-Type": "application/json",
            }
            response = requests.post(
                f"{self.base_url}/mpesa/stkpush/v1/processrequest",
                json=payload,
                headers=headers,
                timeout=REQUEST_TIMEOUT,
            )
            data = response.json()
        except Exception as exc:
            logger.error(
                "M-Pesa STK push failed: %s", redact(str(exc), self.secret_values())
            )
            return self.error_result(f"Failed to initiate M-Pesa payment: {exc}")

        if str(data.get("ResponseCode", "")) != "0":
            description = str(data.get("ResponseDescription") or "request rejected")
            logger.error("M-Pesa STK push rejected: %s", description)
            return self.error_result(f"M-Pesa rejected the request: {description}")

        checkout_request_id = str(data.get("CheckoutRequestID") or "")
        if not checkout_request_id:
            return self.error_result("M-Pesa did not return a checkout request id")

        self.register_reference(checkout_request_id)
        logger.info("M-Pesa STK push accepted for booking %s", request.booking_id)

        return ProviderResult(
            success=True,
            message=(
                f"M-Pesa payment request sent to {phone}. Please check your phone "
                "and enter your PIN to complete payment."
            ),
            instructions={
                "step1": "Check your phone for the M-Pesa prompt",
                "step2": "Enter your M-Pesa PIN",
                "step3": "Confirm payment amount",
                "step4": "Wait for confirmation SMS",
            },
            provider=self.name,
            live=True,
            transaction_updates={
                "checkout_request_id": checkout_request_id,
                "merchant_request_id": f"MR_{checkout_request_id}",
                "provider_reference": checkout_request_id,
                "provider": self.name,
                "live": True,
                "status": "processing",
                "metadata": {"phone": phone},
            },
        )

    def query_status(self, checkout_request_id: str) -> Dict[str, Any]:
        """
        Query the Daraja STK push status endpoint.

        A result code of "0" means Daraja holds the transaction, which is
        reported as a completed payment. Any other result code leaves the
        payment pending because a failed query is not proof of a failed
        payment, the callback of Safaricom is the authoritative signal.

        Args:
            checkout_request_id: The checkout request id returned by Daraja

        Returns:
            A dictionary with the success flag, the status and the receipt
        """
        if not self.is_configured():
            return {
                "success": False,
                "status": "pending",
                "message": "M-Pesa is not configured, the status cannot be queried",
            }

        try:
            response = requests.get(
                f"{self.base_url}/mpesa/stkpushquery/v1/query",
                params={"CheckoutRequestID": checkout_request_id},
                headers={
                    "Authorization": f"Bearer {self.get_access_token()}",
                    "Content-Type": "application/json",
                },
                timeout=REQUEST_TIMEOUT,
            )
            data = response.json()
        except Exception as exc:
            logger.error(
                "M-Pesa status query failed: %s", redact(str(exc), self.secret_values())
            )
            return {
                "success": False,
                "status": "pending",
                "message": f"Failed to check payment status: {exc}",
            }

        result_code = str(data.get("ResultCode", ""))
        description = str(data.get("ResponseDescription") or "")
        if result_code != "0":
            return {
                "success": False,
                "status": "pending",
                "message": description or "M-Pesa has no result for this request",
            }

        return {
            "success": True,
            "status": STATUS_COMPLETED,
            "amount": float(data.get("Amount") or 0),
            "receipt_number": str(data.get("ReceiptNumber") or ""),
            "message": "Payment completed successfully!",
        }

    def verify_webhook(self, headers: Mapping[str, str], body: Any) -> bool:
        """
        Accept a callback that reports a known checkout request id.

        Args:
            headers: The callback headers
            body: The callback body

        Returns:
            True when the callback may be processed
        """
        data = _as_dict(body)
        checkout_request_id = str(data.get("CheckoutRequestID") or "")
        if not checkout_request_id:
            return False

        shortcode = self.get_env("MPESA_SHORTCODE")
        body_shortcode = str(data.get("BusinessShortCode") or "")
        if shortcode and body_shortcode and body_shortcode != shortcode:
            return False

        if self.known_references and checkout_request_id not in self.known_references:
            return False

        return True

    def parse_webhook(self, body: Any) -> WebhookEvent:
        """
        Turn a Daraja callback into a status event.

        Args:
            body: The callback body

        Returns:
            The webhook event
        """
        data = _as_dict(body)
        try:
            result_code = int(data.get("ResultCode"))
        except (TypeError, ValueError):
            result_code = -1

        status = STATUS_COMPLETED if result_code == 0 else STATUS_FAILED
        try:
            amount = float(data.get("Amount") or 0)
        except (TypeError, ValueError):
            amount = 0.0

        return WebhookEvent(
            reference=str(data.get("CheckoutRequestID") or ""),
            status=status,
            amount=amount,
            receipt_number=str(data.get("ReceiptNumber") or ""),
            raw=data,
        )
