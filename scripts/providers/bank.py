"""
Bank transfer provider.
Author: Cavin Otieno
Description: Generates the transfer reference shown to the guest and confirms
             the reconciliation callbacks the reservations team sends.
"""

import hmac
import json
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Mapping, Optional, Set

from scripts.providers.base import (
    SIMULATION_PROVIDER,
    STATUS_COMPLETED,
    STATUS_FAILED,
    STATUS_PENDING,
    PaymentProvider,
    PaymentRequest,
    ProviderResult,
    WebhookEvent,
)

logger = logging.getLogger(__name__)

#: Header that carries the shared secret of a reconciliation callback.
WEBHOOK_SECRET_HEADER = "X-Webhook-Secret"

#: Bank details used when the environment does not configure an account.
DEMO_BANK_DETAILS = {
    "bank_name": "Equity Bank Kenya",
    "account_name": "Sarova Hilltop Hotel",
    "account_number": "1001234567890",
    "branch_code": "050",
    "swift_code": "EQBLKENX",
}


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


class BankTransferProvider(PaymentProvider):
    """Bank transfer provider confirmed by the reservations team."""

    name = "bank_transfer"
    method = "bank_transfer"
    known_references: Set[str] = set()

    def __init__(self, env: Optional[Mapping[str, str]] = None) -> None:
        super().__init__(env)

    def required_variables(self) -> List[str]:
        """Return the bank variables that must be present."""
        return ["BANK_NAME", "BANK_ACCOUNT_NAME", "BANK_ACCOUNT_NUMBER"]

    def secret_values(self) -> List[str]:
        """Return the bank secrets that must never be echoed back."""
        return [self.get_env("BANK_WEBHOOK_SECRET")]

    def generate_reference(self, booking_id: str) -> str:
        """
        Generate the transfer reference the guest has to quote.

        Args:
            booking_id: The booking the transfer pays for

        Returns:
            A unique reference
        """
        stamp = datetime.now().strftime("%Y%m%d")
        unique = uuid.uuid4().hex[:6].upper()
        return f"BT{str(booking_id)[-6:]}{stamp}{unique}"

    def bank_details(self, reference: str) -> Dict[str, str]:
        """
        Return the bank details shown to the guest.

        Args:
            reference: The transfer reference to quote

        Returns:
            The bank details
        """
        if not self.is_configured():
            details = dict(DEMO_BANK_DETAILS)
        else:
            details = {
                "bank_name": self.get_env("BANK_NAME"),
                "account_name": self.get_env("BANK_ACCOUNT_NAME"),
                "account_number": self.get_env("BANK_ACCOUNT_NUMBER"),
                "branch_code": DEMO_BANK_DETAILS["branch_code"],
                "swift_code": self.get_env("BANK_SWIFT_CODE")
                or DEMO_BANK_DETAILS["swift_code"],
            }
        details["reference"] = reference
        return details

    def initiate(self, request: PaymentRequest) -> ProviderResult:
        """
        Generate the transfer reference and the bank details.

        Args:
            request: The payment request

        Returns:
            The provider result
        """
        reference = self.generate_reference(request.booking_id)
        details = self.bank_details(reference)

        if not self.is_configured():
            return self.simulation_result(
                message=(
                    "Bank details are not configured, so the demo account was "
                    "used. Configure the bank variables to show the hotel "
                    "account for real."
                ),
                instructions={
                    "step1": "Use the bank details provided",
                    "step2": f"Reference: {reference}",
                    "step3": "Make the transfer from your bank",
                    "step4": "Keep the receipt for verification",
                },
                transaction_updates={
                    "bank_reference": reference,
                    "bank_details": details,
                    "provider_reference": reference,
                    "provider": SIMULATION_PROVIDER,
                    "live": False,
                    "status": "processing",
                    "metadata": {"bank_reference": reference},
                },
            )

        logger.info("Bank transfer initiated for booking %s", request.booking_id)

        return ProviderResult(
            success=True,
            message="Bank transfer details have been sent to your email.",
            instructions={
                "step1": "Use the bank details provided",
                "step2": f"Reference: {reference}",
                "step3": "Make the transfer from your bank",
                "step4": "Keep the receipt for verification",
            },
            provider=self.name,
            live=True,
            transaction_updates={
                "bank_reference": reference,
                "bank_details": details,
                "provider_reference": reference,
                "provider": self.name,
                "live": True,
                "status": "processing",
                "metadata": {"bank_reference": reference},
            },
        )

    def verify_webhook(self, headers: Mapping[str, str], body: Any) -> bool:
        """
        Confirm a reconciliation callback with the shared secret.

        Args:
            headers: The callback headers
            body: The callback body

        Returns:
            True when the shared secret matches
        """
        secret = self.get_env("BANK_WEBHOOK_SECRET")
        if not secret:
            return False

        provided = _header(headers, WEBHOOK_SECRET_HEADER)
        if not provided:
            return False

        return hmac.compare_digest(provided, secret)

    def parse_webhook(self, body: Any) -> WebhookEvent:
        """
        Turn a reconciliation callback into a status event.

        Args:
            body: The callback body

        Returns:
            The webhook event
        """
        data = _as_dict(body)
        reported = str(data.get("status") or "").strip().lower()
        if reported in (STATUS_COMPLETED, "success", "paid"):
            status = STATUS_COMPLETED
        elif reported in (STATUS_FAILED, "rejected", "cancelled"):
            status = STATUS_FAILED
        else:
            status = STATUS_PENDING

        try:
            amount = float(data.get("amount") or 0)
        except (TypeError, ValueError):
            amount = 0.0

        return WebhookEvent(
            reference=str(data.get("reference") or ""),
            status=status,
            amount=amount,
            receipt_number=str(data.get("receipt_number") or ""),
            raw=data,
        )
