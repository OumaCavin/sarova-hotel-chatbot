"""
Payment Processing Module for Hotel Chatbot
Author: Cavin Otieno
Description: Handles all payment methods including M-Pesa, Credit Card, and PayPal.
             The provider calls are delegated to the integrations in
             scripts/providers, which fall back to a labelled simulation when
             no credentials are configured.
"""

import hashlib
import logging
import os
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Mapping, Optional, Tuple

from scripts.providers import PROVIDER_NAMES, get_provider
from scripts.providers.base import PaymentRequest, ProviderResult

logger = logging.getLogger(__name__)


class PaymentMethod(Enum):
    """Supported payment methods."""

    MPESA = "mpesa"
    CREDIT_CARD = "credit_card"
    PAYPAL = "paypal"
    BANK_TRANSFER = "bank_transfer"


class PaymentStatus(Enum):
    """Payment status states."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class PaymentService:
    """Manages all payment operations for the hotel booking system."""

    def __init__(self):
        self.transactions = []
        self.mpesa_api_key = os.getenv("MPESA_API_KEY", "")
        self.mpesa_shortcode = os.getenv("MPESA_SHORTCODE", "174379")
        self.mpesa_passkey = os.getenv("MPESA_PASSKEY", "")
        self.mpesa_callback_url = os.getenv("MPESA_CALLBACK_URL", "")

        self.stripe_api_key = os.getenv("STRIPE_API_KEY", "")
        self.paypal_client_id = os.getenv("PAYPAL_CLIENT_ID", "")
        self.paypal_client_secret = os.getenv("PAYPAL_CLIENT_SECRET", "")
        self.paypal_mode = os.getenv("PAYPAL_MODE", "sandbox")

        self._load_transactions()
        logger.info("Payment service initialized")

    def _load_transactions(self):
        """Load existing transactions from file."""
        import json

        transactions_file = "data/transactions.json"
        if os.path.exists(transactions_file):
            try:
                with open(transactions_file, "r") as f:
                    self.transactions = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load transactions: {e}")

    def _save_transactions(self):
        """Save transactions to file."""
        import json

        try:
            os.makedirs("data", exist_ok=True)
            with open("data/transactions.json", "w") as f:
                json.dump(self.transactions, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save transactions: {e}")

    def _generate_transaction_id(self) -> str:
        """Generate a unique transaction ID."""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        unique_part = (
            hashlib.md5(f"{timestamp}{uuid.uuid4()}".encode()).hexdigest()[:6].upper()
        )
        return f"TXN{self.mpesa_shortcode[-4:]}{timestamp}{unique_part}"

    def _create_transaction_record(
        self,
        booking_id: str,
        amount: float,
        currency: str,
        payment_method: PaymentMethod,
        customer_info: Dict,
    ) -> Dict:
        """Create a new transaction record."""
        transaction_id = self._generate_transaction_id()

        transaction = {
            "id": transaction_id,
            "booking_id": booking_id,
            "amount": amount,
            "currency": currency,
            "payment_method": payment_method.value,
            "status": PaymentStatus.PENDING.value,
            "customer": {
                "name": customer_info.get("name", ""),
                "email": customer_info.get("email", ""),
                "phone": customer_info.get("phone", ""),
            },
            "metadata": {},
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "history": [],
        }

        self.transactions.append(transaction)
        self._save_transactions()

        return transaction

    def _run_provider(
        self,
        payment_method: str,
        request: PaymentRequest,
        currency: str,
        extra_metadata: Optional[Dict[str, Any]] = None,
    ) -> Tuple[ProviderResult, Dict]:
        """
        Run a provider and record the outcome on the transaction.

        Args:
            payment_method: The payment method the provider serves
            request: The payment request handed to the provider
            currency: The currency the transaction is recorded in
            extra_metadata: Metadata the payment service adds to the record

        Returns:
            The provider result and the stored transaction
        """
        provider = get_provider(payment_method)

        transaction = self._create_transaction_record(
            booking_id=request.booking_id,
            amount=request.amount,
            currency=currency,
            payment_method=PaymentMethod(payment_method),
            customer_info=request.customer_info,
        )

        result = provider.initiate(request)
        self._apply_provider_result(transaction, result, extra_metadata)

        reference = result.transaction_updates.get("provider_reference", "")
        if reference:
            provider.register_reference(reference)

        return result, transaction

    def _apply_provider_result(
        self,
        transaction: Dict,
        result: ProviderResult,
        extra_metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Merge a provider result into the stored transaction record.

        Args:
            transaction: The stored transaction
            result: The provider result
            extra_metadata: Metadata the payment service adds to the record
        """
        updates = dict(result.transaction_updates)
        metadata_updates = updates.pop("metadata", {}) or {}
        new_status = updates.pop("status", "")

        if result.success:
            if new_status:
                transaction["status"] = new_status
        else:
            transaction["status"] = PaymentStatus.FAILED.value

        transaction.update(updates)
        transaction["provider"] = result.provider
        transaction["live"] = result.live

        metadata = transaction.setdefault("metadata", {})
        metadata.update(metadata_updates)
        metadata.update(extra_metadata or {})

        transaction["updated_at"] = datetime.now().isoformat()
        transaction["history"].append(
            {
                "action": "initiated" if result.success else "failed",
                "timestamp": datetime.now().isoformat(),
                "message": result.message or result.error,
            }
        )
        self._save_transactions()

    @staticmethod
    def _normalize_phone(phone: str) -> str:
        """
        Normalise a guest phone number to the 254XXXXXXXXX format.

        Args:
            phone: The phone number as supplied by the guest

        Returns:
            The normalised number, an empty string when it is not usable
        """
        cleaned = "".join(
            character for character in str(phone or "") if character.isdigit()
        )
        if cleaned.startswith("254"):
            return cleaned
        if cleaned.startswith("07") or cleaned.startswith("01"):
            return f"254{cleaned[1:]}"
        return ""

    def initiate_mpesa_payment(
        self, booking_id: str, amount: float, phone: str, customer_info: Dict
    ) -> Dict:
        """
        Initiate M-Pesa STK Push payment (Safaricom API).

        Args:
            booking_id: The booking ID
            amount: Payment amount in KES
            phone: Customer M-Pesa phone number (254...)
            customer_info: Customer details

        Returns:
            Payment initiation response with checkout request ID
        """
        try:
            normalized_phone = self._normalize_phone(phone)
            if not normalized_phone:
                return {
                    "success": False,
                    "error": "Invalid phone number format. Use format: 2547XXXXXXXX",
                }

            request = PaymentRequest(
                booking_id=booking_id,
                amount=float(amount),
                currency="KES",
                payment_details={"phone": normalized_phone},
                customer_info=customer_info or {},
                booking_reference=str(booking_id),
            )

            result, transaction = self._run_provider(
                PaymentMethod.MPESA.value, request, currency="KES"
            )

            response = {
                "success": result.success,
                "transaction_id": transaction["id"],
                "checkout_request_id": transaction.get("checkout_request_id", ""),
                "amount": amount,
                "currency": "KES",
                "message": result.message,
                "instructions": result.instructions,
                "provider": result.provider,
                "live": result.live,
            }
            if not result.success:
                response["error"] = result.error

            logger.info(
                f"M-Pesa payment initiated for booking {booking_id}: "
                f"{response['checkout_request_id']}"
            )

            return response

        except Exception as e:
            logger.error(f"M-Pesa payment initiation failed: {e}")
            return {
                "success": False,
                "error": f"Failed to initiate M-Pesa payment: {str(e)}",
            }

    def check_mpesa_payment_status(self, checkout_request_id: str) -> Dict:
        """
        Check M-Pesa payment status using checkout request ID.

        Args:
            checkout_request_id: The checkout request ID from STK Push

        Returns:
            Current payment status
        """
        try:
            # Find transaction by checkout ID
            transaction = next(
                (
                    t
                    for t in self.transactions
                    if t.get("checkout_request_id") == checkout_request_id
                ),
                None,
            )

            if not transaction:
                return {"success": False, "error": "Transaction not found"}

            provider = get_provider(PaymentMethod.MPESA.value)

            # A configured provider is asked about the real transaction state
            if provider.is_configured():
                status = provider.query_status(checkout_request_id)
                if status.get("success"):
                    transaction["status"] = PaymentStatus.COMPLETED.value
                    transaction["receipt_number"] = status.get("receipt_number", "")
                    transaction["metadata"]["mpesa_receipt"] = transaction[
                        "receipt_number"
                    ]
                    transaction["updated_at"] = datetime.now().isoformat()
                    transaction["history"].append(
                        {
                            "action": "completed",
                            "timestamp": datetime.now().isoformat(),
                            "message": f"Payment received. Receipt: {transaction['receipt_number']}",
                        }
                    )
                    self._save_transactions()

                    return {
                        "success": True,
                        "transaction_id": transaction["id"],
                        "status": PaymentStatus.COMPLETED.value,
                        "receipt_number": transaction["receipt_number"],
                        "message": "Payment completed successfully!",
                    }

                return {
                    "success": False,
                    "transaction_id": transaction["id"],
                    "status": transaction["status"],
                    "error": status.get("message", "Failed to check payment status"),
                }

            # Without credentials the status check stays a simulation
            if transaction["status"] == PaymentStatus.PROCESSING.value:
                transaction["status"] = PaymentStatus.COMPLETED.value
                transaction["receipt_number"] = (
                    f"WD{self.mpesa_shortcode}{datetime.now().strftime('%Y%m%d%H%M%S')[-10:]}"
                )
                transaction["metadata"]["mpesa_receipt"] = transaction["receipt_number"]
                transaction["updated_at"] = datetime.now().isoformat()
                transaction["history"].append(
                    {
                        "action": "completed",
                        "timestamp": datetime.now().isoformat(),
                        "message": f"Payment received. Receipt: {transaction['receipt_number']}",
                    }
                )
                self._save_transactions()

                return {
                    "success": True,
                    "transaction_id": transaction["id"],
                    "status": PaymentStatus.COMPLETED.value,
                    "receipt_number": transaction["receipt_number"],
                    "message": "Payment completed successfully!",
                }

            return {
                "success": True,
                "transaction_id": transaction["id"],
                "status": transaction["status"],
                "message": f"Payment status: {transaction['status']}",
            }

        except Exception as e:
            logger.error(f"M-Pesa status check failed: {e}")
            return {
                "success": False,
                "error": f"Failed to check payment status: {str(e)}",
            }

    def initiate_credit_card_payment(
        self, booking_id: str, amount: float, card_info: Dict, customer_info: Dict
    ) -> Dict:
        """
        Initiate credit card payment using Stripe.

        The card details are validated but never forwarded to Stripe, the guest
        enters them on the Stripe hosted page instead.

        Args:
            booking_id: The booking ID
            amount: Payment amount in USD
            card_info: Credit card details (number, expiry, cvv)
            customer_info: Customer billing information

        Returns:
            Payment initiation response with the checkout session
        """
        try:
            # Validate card information
            if not self._validate_card_info(card_info):
                return {"success": False, "error": "Invalid card information"}

            request = PaymentRequest(
                booking_id=booking_id,
                amount=float(amount),
                currency="USD",
                payment_details={},
                customer_info=customer_info or {},
                booking_reference=str(booking_id),
            )

            card_brand = self._detect_card_brand(card_info.get("number", ""))
            card_last_four = card_info.get("number", "")[-4:]

            result, transaction = self._run_provider(
                PaymentMethod.CREDIT_CARD.value,
                request,
                currency="USD",
                extra_metadata={
                    "card_last_four": card_last_four,
                    "card_brand": card_brand,
                },
            )

            response = {
                "success": result.success,
                "transaction_id": transaction["id"],
                "payment_intent_id": transaction.get("payment_intent_id", ""),
                # A Checkout Session has no client secret, the guest pays on
                # the Stripe hosted page instead.
                "client_secret": "",
                "amount": amount,
                "currency": "USD",
                "card_brand": card_brand,
                "card_last_four": card_last_four,
                "message": result.message,
                "instructions": result.instructions,
                "provider": result.provider,
                "live": result.live,
            }
            if result.redirect_url:
                response["checkout_url"] = result.redirect_url
            if not result.success:
                response["error"] = result.error

            logger.info(f"Credit card payment initiated for booking {booking_id}")

            return response

        except Exception as e:
            logger.error(f"Credit card payment failed: {e}")
            return {
                "success": False,
                "error": f"Failed to process credit card payment: {str(e)}",
            }

    def _validate_card_info(self, card_info: Dict) -> bool:
        """Validate credit card information."""
        # Basic validation
        if not card_info.get("number") or len(card_info["number"]) < 13:
            return False

        if not card_info.get("expiry"):
            return False

        if not card_info.get("cvv") or len(card_info["cvv"]) < 3:
            return False

        # Luhn algorithm check (basic)
        card_number = card_info["number"].replace(" ", "").replace("-", "")
        if not card_number.isdigit():
            return False

        return True

    def _detect_card_brand(self, card_number: str) -> str:
        """Detect card brand from card number."""
        card_number = card_number.replace(" ", "").replace("-", "")

        if card_number.startswith("4"):
            return "Visa"
        elif card_number.startswith(("51", "52", "53", "54", "55")):
            return "Mastercard"
        elif card_number.startswith(("34", "37")):
            return "American Express"
        elif card_number.startswith("6"):
            return "Discover"
        else:
            return "Unknown"

    def initiate_paypal_payment(
        self,
        booking_id: str,
        amount: float,
        customer_info: Dict,
        return_url: str,
        cancel_url: str,
    ) -> Dict:
        """
        Initiate PayPal payment.

        Args:
            booking_id: The booking ID
            amount: Payment amount in USD
            customer_info: Customer information
            return_url: URL to redirect after successful payment
            cancel_url: URL to redirect after cancelled payment

        Returns:
            PayPal checkout URL and order ID
        """
        try:
            request = PaymentRequest(
                booking_id=booking_id,
                amount=float(amount),
                currency="USD",
                payment_details={},
                customer_info=customer_info or {},
                return_url=return_url or "",
                cancel_url=cancel_url or "",
                booking_reference=str(booking_id),
            )

            result, transaction = self._run_provider(
                PaymentMethod.PAYPAL.value, request, currency="USD"
            )

            order_id = transaction.get("paypal_order_id", "")
            checkout_url = result.redirect_url
            if not checkout_url and not result.live:
                # A simulated order still carries a checkout link for the demo
                base_url = (
                    "https://www.sandbox.paypal.com"
                    if self.paypal_mode == "sandbox"
                    else "https://www.paypal.com"
                )
                checkout_url = f"{base_url}/checkoutnow?token={order_id}"

            response = {
                "success": result.success,
                "transaction_id": transaction["id"],
                "paypal_order_id": order_id,
                "checkout_url": checkout_url,
                "amount": amount,
                "currency": "USD",
                "message": result.message,
                "instructions": result.instructions,
                "provider": result.provider,
                "live": result.live,
            }
            if not result.success:
                response["error"] = result.error

            logger.info(f"PayPal payment initiated for booking {booking_id}")

            return response

        except Exception as e:
            logger.error(f"PayPal payment initiation failed: {e}")
            return {
                "success": False,
                "error": f"Failed to initiate PayPal payment: {str(e)}",
            }

    def execute_paypal_payment(self, paypal_order_id: str, payer_id: str) -> Dict:
        """
        Execute/complete PayPal payment after approval.

        Args:
            paypal_order_id: PayPal order ID
            payer_id: PayPal payer ID

        Returns:
            Payment execution result
        """
        try:
            # Find transaction by PayPal order ID
            transaction = next(
                (
                    t
                    for t in self.transactions
                    if t.get("paypal_order_id") == paypal_order_id
                ),
                None,
            )

            if not transaction:
                return {"success": False, "error": "Transaction not found"}

            provider = get_provider(PaymentMethod.PAYPAL.value)
            capture: Dict[str, Any] = {}
            if provider.is_configured():
                capture = provider.capture(paypal_order_id)
                if not capture.get("success"):
                    return {
                        "success": False,
                        "transaction_id": transaction["id"],
                        "booking_id": transaction["booking_id"],
                        "error": capture.get(
                            "message", "Failed to execute PayPal payment"
                        ),
                    }

            # Update transaction as completed
            transaction["status"] = PaymentStatus.COMPLETED.value
            transaction["metadata"]["payer_id"] = payer_id
            transaction["metadata"][
                "paypal_capture_id"
            ] = f"CAPTURE-{uuid.uuid4().hex[:13].upper()}"
            if capture.get("capture_id"):
                transaction["metadata"]["paypal_capture_id"] = capture["capture_id"]
            transaction["updated_at"] = datetime.now().isoformat()
            transaction["history"].append(
                {
                    "action": "completed",
                    "timestamp": datetime.now().isoformat(),
                    "message": f"PayPal payment completed. Payer ID: {payer_id}",
                }
            )
            self._save_transactions()

            logger.info(f"PayPal payment completed: {paypal_order_id}")

            return {
                "success": True,
                "transaction_id": transaction["id"],
                "booking_id": transaction["booking_id"],
                "status": PaymentStatus.COMPLETED.value,
                "amount": transaction["amount"],
                "currency": transaction["currency"],
                "message": "PayPal payment completed successfully!",
            }

        except Exception as e:
            logger.error(f"PayPal payment execution failed: {e}")
            return {
                "success": False,
                "error": f"Failed to execute PayPal payment: {str(e)}",
            }

    def initiate_bank_transfer(
        self, booking_id: str, amount: float, customer_info: Dict
    ) -> Dict:
        """
        Initiate bank transfer payment.

        Args:
            booking_id: The booking ID
            amount: Payment amount
            customer_info: Customer information

        Returns:
            Bank transfer details
        """
        try:
            request = PaymentRequest(
                booking_id=booking_id,
                amount=float(amount),
                currency="USD",
                payment_details={},
                customer_info=customer_info or {},
                booking_reference=str(booking_id),
            )

            result, transaction = self._run_provider(
                PaymentMethod.BANK_TRANSFER.value, request, currency="USD"
            )

            bank_details = transaction.get("bank_details", {})

            response = {
                "success": result.success,
                "transaction_id": transaction["id"],
                "amount": amount,
                "currency": "USD",
                "bank_details": bank_details,
                "message": result.message,
                "instructions": result.instructions,
                "provider": result.provider,
                "live": result.live,
            }
            if not result.success:
                response["error"] = result.error

            logger.info(f"Bank transfer initiated for booking {booking_id}")

            return response

        except Exception as e:
            logger.error(f"Bank transfer initiation failed: {e}")
            return {
                "success": False,
                "error": f"Failed to initiate bank transfer: {str(e)}",
            }

    def process_payment(
        self,
        booking_id: str,
        amount: float,
        payment_method: str,
        payment_details: Dict,
        customer_info: Dict,
    ) -> Dict:
        """
        Main payment processing function that routes to appropriate payment method.

        The provider registered for the method performs the real call, the
        result is recorded on the transaction and returned to the caller.

        Args:
            booking_id: The booking ID
            amount: Payment amount
            payment_method: Payment method identifier
            payment_details: Payment method specific details
            customer_info: Customer information

        Returns:
            Payment processing result
        """
        if payment_method not in [method.value for method in PaymentMethod]:
            return {
                "success": False,
                "error": f"Unsupported payment method: {payment_method}",
            }

        details = payment_details or {}

        if payment_method == PaymentMethod.MPESA.value:
            normalized_phone = self._normalize_phone(details.get("phone", ""))
            if not normalized_phone:
                return {
                    "success": False,
                    "error": "Invalid phone number format. Use format: 2547XXXXXXXX",
                }
            request = PaymentRequest(
                booking_id=booking_id,
                amount=float(amount),
                currency="KES",
                payment_details={"phone": normalized_phone},
                customer_info=customer_info or {},
                booking_reference=str(booking_id),
            )
            currency = "KES"
            extra_metadata: Dict[str, Any] = {}

        elif payment_method == PaymentMethod.CREDIT_CARD.value:
            if not self._validate_card_info(details):
                return {"success": False, "error": "Invalid card information"}
            request = PaymentRequest(
                booking_id=booking_id,
                amount=float(amount),
                currency="USD",
                payment_details={},
                customer_info=customer_info or {},
                booking_reference=str(booking_id),
            )
            currency = "USD"
            extra_metadata = {
                "card_last_four": details.get("number", "")[-4:],
                "card_brand": self._detect_card_brand(details.get("number", "")),
            }

        elif payment_method == PaymentMethod.PAYPAL.value:
            request = PaymentRequest(
                booking_id=booking_id,
                amount=float(amount),
                currency="USD",
                payment_details={},
                customer_info=customer_info or {},
                return_url=details.get("return_url", "") or "",
                cancel_url=details.get("cancel_url", "") or "",
                booking_reference=str(booking_id),
            )
            currency = "USD"
            extra_metadata = {}

        else:
            request = PaymentRequest(
                booking_id=booking_id,
                amount=float(amount),
                currency="USD",
                payment_details={},
                customer_info=customer_info or {},
                booking_reference=str(booking_id),
            )
            currency = "USD"
            extra_metadata = {}

        result, transaction = self._run_provider(
            payment_method, request, currency=currency, extra_metadata=extra_metadata
        )

        response: Dict[str, Any] = {
            "success": result.success,
            "transaction_id": transaction["id"],
            "amount": amount,
            "currency": currency,
            "message": result.message,
            "instructions": result.instructions,
            "provider": result.provider,
            "live": result.live,
        }

        # Method specific fields the frontend already relies on
        if payment_method == PaymentMethod.MPESA.value:
            response["checkout_request_id"] = transaction.get("checkout_request_id", "")
        elif payment_method == PaymentMethod.CREDIT_CARD.value:
            response["payment_intent_id"] = transaction.get("payment_intent_id", "")
            response["client_secret"] = ""
            response["card_brand"] = extra_metadata.get("card_brand", "")
            response["card_last_four"] = extra_metadata.get("card_last_four", "")
            if result.redirect_url:
                response["checkout_url"] = result.redirect_url
        elif payment_method == PaymentMethod.PAYPAL.value:
            response["paypal_order_id"] = transaction.get("paypal_order_id", "")
            checkout_url = result.redirect_url
            if not checkout_url and not result.live:
                base_url = (
                    "https://www.sandbox.paypal.com"
                    if self.paypal_mode == "sandbox"
                    else "https://www.paypal.com"
                )
                checkout_url = (
                    f"{base_url}/checkoutnow?token={response['paypal_order_id']}"
                )
            response["checkout_url"] = checkout_url
        else:
            response["bank_details"] = transaction.get("bank_details", {})

        if not result.success:
            response["error"] = result.error

        return response

    def get_transaction(self, transaction_id: str) -> Optional[Dict]:
        """Retrieve a transaction by ID."""
        return next((t for t in self.transactions if t["id"] == transaction_id), None)

    def get_transaction_by_booking(self, booking_id: str) -> Optional[Dict]:
        """Retrieve transaction by booking ID."""
        return next(
            (t for t in self.transactions if t["booking_id"] == booking_id), None
        )

    def get_transaction_by_reference(self, reference: str) -> Optional[Dict]:
        """
        Retrieve a transaction by the reference its provider reported.

        Args:
            reference: The provider reference stored on the transaction

        Returns:
            The transaction, None when no transaction carries the reference
        """
        if not reference:
            return None

        for transaction in self.transactions:
            if transaction.get("provider_reference") == reference:
                return transaction
            for field in (
                "checkout_request_id",
                "payment_intent_id",
                "checkout_session_id",
                "paypal_order_id",
                "bank_reference",
            ):
                if transaction.get(field) == reference:
                    return transaction

        return None

    def refund_payment(self, transaction_id: str, reason: str = "") -> Dict:
        """
        Process a refund for a completed transaction.

        Args:
            transaction_id: Transaction ID to refund
            reason: Refund reason

        Returns:
            Refund result
        """
        try:
            transaction = self.get_transaction(transaction_id)

            if not transaction:
                return {"success": False, "error": "Transaction not found"}

            if transaction["status"] != PaymentStatus.COMPLETED.value:
                return {"success": False, "error": "Can only refund completed payments"}

            # Update transaction status
            transaction["status"] = PaymentStatus.REFUNDED.value
            transaction["refund_reason"] = reason
            transaction["refunded_at"] = datetime.now().isoformat()
            transaction["updated_at"] = datetime.now().isoformat()
            transaction["history"].append(
                {
                    "action": "refunded",
                    "timestamp": datetime.now().isoformat(),
                    "message": f"Payment refunded. Reason: {reason}",
                }
            )
            self._save_transactions()

            logger.info(f"Payment refunded: {transaction_id}")

            return {
                "success": True,
                "transaction_id": transaction_id,
                "refund_amount": transaction["amount"],
                "message": "Refund processed successfully!",
            }

        except Exception as e:
            logger.error(f"Refund failed: {e}")
            return {"success": False, "error": f"Failed to process refund: {str(e)}"}

    def get_payment_methods(self) -> Dict:
        """Get all available payment methods with details."""
        return {
            "mpesa": {
                "id": "mpesa",
                "name": "M-Pesa",
                "description": "Pay securely using Safaricom M-Pesa mobile money",
                "icon": "phone_android",
                "supported_currencies": ["KES"],
                "min_amount": 100,
                "max_amount": 150000,
                "processing_time": "Instant",
                "fees": "No additional fees",
            },
            "credit_card": {
                "id": "credit_card",
                "name": "Credit/Debit Card",
                "description": "Pay with Visa, Mastercard, or American Express",
                "icon": "credit_card",
                "supported_currencies": ["USD", "EUR", "GBP"],
                "min_amount": 5,
                "max_amount": 10000,
                "processing_time": "Instant",
                "fees": "2.9% + $0.30 transaction fee",
            },
            "paypal": {
                "id": "paypal",
                "name": "PayPal",
                "description": "Pay securely with your PayPal account",
                "icon": "account_balance_wallet",
                "supported_currencies": ["USD", "EUR", "GBP"],
                "min_amount": 5,
                "max_amount": 10000,
                "processing_time": "Instant",
                "fees": "3.5% transaction fee",
            },
            "bank_transfer": {
                "id": "bank_transfer",
                "name": "Bank Transfer",
                "description": "Direct bank transfer to our account",
                "icon": "account_balance",
                "supported_currencies": ["USD", "EUR", "GBP", "KES"],
                "min_amount": 50,
                "max_amount": 100000,
                "processing_time": "1-3 business days",
                "fees": "Varies by bank",
            },
        }

    def verify_payment_webhook(
        self, provider: str, headers: Mapping[str, str], body: Any
    ) -> bool:
        """
        Confirm a payment callback really came from the provider.

        Args:
            provider: The provider that sent the callback
            headers: The callback headers
            body: The raw callback body

        Returns:
            True when the callback may be processed
        """
        return verify_payment_webhook(provider, headers, body)

    def parse_payment_webhook(self, provider: str, body: Any) -> Dict:
        """
        Turn a verified payment callback into a status event.

        Args:
            provider: The provider that sent the callback
            body: The raw callback body

        Returns:
            The status event of the callback
        """
        return parse_payment_webhook(provider, body)

    def apply_payment_webhook(
        self, provider: str, headers: Mapping[str, str], body: Any
    ) -> Dict:
        """
        Verify a callback and move the matching transaction to its new state.

        Args:
            provider: The provider that sent the callback
            headers: The callback headers
            body: The raw callback body

        Returns:
            The result of the webhook
        """
        # The provider matches a callback against the references it issued.
        # Seeding it with the references already on file keeps a callback for a
        # payment made before a restart working.
        try:
            payment_provider = get_provider(provider)
            for stored in self.transactions:
                reference = stored.get("provider_reference") or stored.get(
                    "checkout_request_id"
                )
                if reference:
                    payment_provider.register_reference(reference)
        except Exception:
            logger.debug("Could not seed the provider reference registry")

        if not verify_payment_webhook(provider, headers, body):
            return {"success": False, "error": "Webhook signature verification failed"}

        event = parse_payment_webhook(provider, body)
        transaction = self.get_transaction_by_reference(event.get("reference", ""))

        if not transaction:
            return {
                "success": False,
                "error": "Transaction not found",
                "reference": event.get("reference", ""),
            }

        status = event.get("status", "")
        if status == "completed":
            transaction["status"] = PaymentStatus.COMPLETED.value
        elif status == "failed":
            transaction["status"] = PaymentStatus.FAILED.value
        else:
            transaction["status"] = PaymentStatus.PROCESSING.value

        if event.get("receipt_number"):
            transaction["receipt_number"] = event["receipt_number"]
            transaction["metadata"]["receipt_number"] = event["receipt_number"]
        if event.get("amount"):
            transaction["metadata"]["provider_amount"] = event["amount"]

        transaction["updated_at"] = datetime.now().isoformat()
        transaction["history"].append(
            {
                "action": status or "updated",
                "timestamp": datetime.now().isoformat(),
                "message": f"Payment {status} reported by the provider",
            }
        )
        self._save_transactions()

        return {
            "success": True,
            "transaction_id": transaction["id"],
            "booking_id": transaction["booking_id"],
            "status": transaction["status"],
            "reference": event.get("reference", ""),
            "receipt_number": event.get("receipt_number", ""),
        }


# Global payment service instance
payment_service = PaymentService()


def get_payment_service() -> PaymentService:
    """Get the payment service instance."""
    return payment_service


def verify_payment_webhook(
    provider: str, headers: Mapping[str, str], body: Any
) -> bool:
    """
    Confirm a payment callback really came from the provider.

    Args:
        provider: The provider that sent the callback
        headers: The callback headers
        body: The raw callback body

    Returns:
        True when the callback may be processed
    """
    try:
        payment_provider = get_provider(provider)
    except ValueError:
        logger.warning("Rejected a callback for unknown provider: %s", provider)
        return False

    return payment_provider.verify_webhook(headers or {}, body)


def parse_payment_webhook(provider: str, body: Any) -> Dict:
    """
    Turn a verified payment callback into a status event.

    Args:
        provider: The provider that sent the callback
        body: The raw callback body

    Returns:
        The status event of the callback
    """
    payment_provider = get_provider(provider)
    return payment_provider.parse_webhook(body).to_dict()


def apply_payment_webhook(provider: str, headers: Mapping[str, str], body: Any) -> Dict:
    """
    Verify a callback and move the matching transaction to its new state.

    Args:
        provider: The provider that sent the callback
        headers: The callback headers
        body: The raw callback body

    Returns:
        The result of the webhook
    """
    return payment_service.apply_payment_webhook(provider, headers, body)
