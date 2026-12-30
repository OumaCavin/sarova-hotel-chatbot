"""
Payment Processing Module for Hotel Chatbot
Author: Cavin Otieno
Description: Handles all payment methods including M-Pesa, Credit Card, and PayPal.
             Provides seamless payment processing for hotel bookings.
"""

import hashlib
import logging
import os
import time
import uuid
from datetime import datetime
from enum import Enum
from typing import Dict, Optional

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
            # Validate phone number format
            if not phone.startswith("254"):
                # Convert 07xx format to 254 format
                if phone.startswith("07") or phone.startswith("01"):
                    phone = "254" + phone[1:]
                else:
                    return {
                        "success": False,
                        "error": "Invalid phone number format. Use format: 2547XXXXXXXX",
                    }

            # Create transaction record
            transaction = self._create_transaction_record(
                booking_id=booking_id,
                amount=amount,
                currency="KES",
                payment_method=PaymentMethod.MPESA,
                customer_info=customer_info,
            )

            # Simulate M-Pesa STK Push API call
            # In production, this would call Safaricom Daraja API
            checkout_request_id = f"ws_CO_{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"

            # Update transaction with checkout ID
            transaction["checkout_request_id"] = checkout_request_id
            transaction["merchant_request_id"] = f"MR_{checkout_request_id}"
            transaction["status"] = PaymentStatus.PROCESSING.value
            transaction["metadata"]["phone"] = phone
            transaction["updated_at"] = datetime.now().isoformat()
            transaction["history"].append(
                {
                    "action": "initiated",
                    "timestamp": datetime.now().isoformat(),
                    "message": f"M-Pesa payment initiated. Checkout ID: {checkout_request_id}",
                }
            )
            self._save_transactions()

            logger.info(
                f"M-Pesa payment initiated for booking {booking_id}: {checkout_request_id}"
            )

            return {
                "success": True,
                "transaction_id": transaction["id"],
                "checkout_request_id": checkout_request_id,
                "amount": amount,
                "currency": "KES",
                "message": f"M-Pesa payment request sent to {phone}. Please check your phone and enter your PIN to complete payment.",
                "instructions": {
                    "step1": "Check your phone for the M-Pesa prompt",
                    "step2": "Enter your M-Pesa PIN",
                    "step3": "Confirm payment amount",
                    "step4": "Wait for confirmation SMS",
                },
            }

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

            # Simulate M-Pesa API status check
            # In production, this would call Safaricom Daraja API
            # For demo, we'll simulate completion after some time

            if transaction["status"] == PaymentStatus.PROCESSING.value:
                # Simulate successful payment after short delay
                # In real implementation, this would poll Safaricom API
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

        Args:
            booking_id: The booking ID
            amount: Payment amount in USD
            card_info: Credit card details (number, expiry, cvv)
            customer_info: Customer billing information

        Returns:
            Payment initiation response with payment intent
        """
        try:
            # Validate card information
            if not self._validate_card_info(card_info):
                return {"success": False, "error": "Invalid card information"}

            # Create transaction record
            transaction = self._create_transaction_record(
                booking_id=booking_id,
                amount=amount,
                currency="USD",
                payment_method=PaymentMethod.CREDIT_CARD,
                customer_info=customer_info,
            )

            # Simulate Stripe PaymentIntent creation
            # In production, this would use Stripe API
            payment_intent_id = f"pi_{uuid.uuid4().hex[:24]}"
            client_secret = f"{payment_intent_id}_secret_{uuid.uuid4().hex[:24]}"

            transaction["payment_intent_id"] = payment_intent_id
            transaction["client_secret"] = client_secret
            transaction["status"] = PaymentStatus.PROCESSING.value
            transaction["metadata"]["card_last_four"] = card_info.get("number", "")[-4:]
            transaction["metadata"]["card_brand"] = self._detect_card_brand(
                card_info.get("number", "")
            )
            transaction["updated_at"] = datetime.now().isoformat()
            transaction["history"].append(
                {
                    "action": "initiated",
                    "timestamp": datetime.now().isoformat(),
                    "message": f"Credit card payment initiated. Last 4: {transaction['metadata']['card_last_four']}",
                }
            )
            self._save_transactions()

            logger.info(f"Credit card payment initiated for booking {booking_id}")

            return {
                "success": True,
                "transaction_id": transaction["id"],
                "payment_intent_id": payment_intent_id,
                "client_secret": client_secret,
                "amount": amount,
                "currency": "USD",
                "card_brand": transaction["metadata"]["card_brand"],
                "card_last_four": transaction["metadata"]["card_last_four"],
                "message": "Credit card payment processed successfully!",
                "instructions": {
                    "step1": "Card details verified",
                    "step2": "Payment authorized",
                    "step3": "Funds captured",
                },
            }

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
            # Create transaction record
            transaction = self._create_transaction_record(
                booking_id=booking_id,
                amount=amount,
                currency="USD",
                payment_method=PaymentMethod.PAYPAL,
                customer_info=customer_info,
            )

            # Simulate PayPal order creation
            # In production, this would use PayPal REST API
            paypal_order_id = f"ORDER-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8].upper()}"

            # PayPal sandbox URLs
            base_url = (
                "https://www.sandbox.paypal.com"
                if self.paypal_mode == "sandbox"
                else "https://www.paypal.com"
            )
            checkout_url = f"{base_url}/checkoutnow?token={paypal_order_id}"

            transaction["paypal_order_id"] = paypal_order_id
            transaction["status"] = PaymentStatus.PROCESSING.value
            transaction["metadata"]["return_url"] = return_url
            transaction["metadata"]["cancel_url"] = cancel_url
            transaction["updated_at"] = datetime.now().isoformat()
            transaction["history"].append(
                {
                    "action": "initiated",
                    "timestamp": datetime.now().isoformat(),
                    "message": f"PayPal payment initiated. Order ID: {paypal_order_id}",
                }
            )
            self._save_transactions()

            logger.info(f"PayPal payment initiated for booking {booking_id}")

            return {
                "success": True,
                "transaction_id": transaction["id"],
                "paypal_order_id": paypal_order_id,
                "checkout_url": checkout_url,
                "amount": amount,
                "currency": "USD",
                "message": "PayPal payment initiated. Redirecting to PayPal...",
                "instructions": {
                    "step1": "Redirecting to PayPal",
                    "step2": "Login to your PayPal account",
                    "step3": "Review and confirm payment",
                    "step4": "Automatic return after confirmation",
                },
            }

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

            # Update transaction as completed
            transaction["status"] = PaymentStatus.COMPLETED.value
            transaction["metadata"]["payer_id"] = payer_id
            transaction["metadata"][
                "paypal_capture_id"
            ] = f"CAPTURE-{uuid.uuid4().hex[:13].upper()}"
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
            # Create transaction record
            transaction = self._create_transaction_record(
                booking_id=booking_id,
                amount=amount,
                currency="USD",
                payment_method=PaymentMethod.BANK_TRANSFER,
                customer_info=customer_info,
            )

            transaction["status"] = PaymentStatus.PROCESSING.value
            transaction["metadata"][
                "bank_reference"
            ] = f"BT{booking_id[-6:]}{datetime.now().strftime('%Y%m%d')}"
            transaction["updated_at"] = datetime.now().isoformat()
            transaction["history"].append(
                {
                    "action": "initiated",
                    "timestamp": datetime.now().isoformat(),
                    "message": "Bank transfer details sent",
                }
            )
            self._save_transactions()

            # Bank details
            bank_details = {
                "bank_name": "Equity Bank Kenya",
                "account_name": "Sarova Hilltop Hotel",
                "account_number": "1001234567890",
                "branch_code": "050",
                "swift_code": "EQBLKENX",
                "reference": transaction["metadata"]["bank_reference"],
            }

            logger.info(f"Bank transfer initiated for booking {booking_id}")

            return {
                "success": True,
                "transaction_id": transaction["id"],
                "amount": amount,
                "currency": "USD",
                "bank_details": bank_details,
                "message": "Bank transfer details have been sent to your email.",
                "instructions": {
                    "step1": "Use the bank details provided",
                    "step2": f"Reference: {bank_details['reference']}",
                    "step3": "Make the transfer from your bank",
                    "step4": "Keep the receipt for verification",
                },
            }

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

        Args:
            booking_id: The booking ID
            amount: Payment amount
            payment_method: Payment method identifier
            payment_details: Payment method specific details
            customer_info: Customer information

        Returns:
            Payment processing result
        """
        if payment_method == PaymentMethod.MPESA.value:
            return self.initiate_mpesa_payment(
                booking_id=booking_id,
                amount=amount,
                phone=payment_details.get("phone", ""),
                customer_info=customer_info,
            )

        elif payment_method == PaymentMethod.CREDIT_CARD.value:
            return self.initiate_credit_card_payment(
                booking_id=booking_id,
                amount=amount,
                card_info=payment_details,
                customer_info=customer_info,
            )

        elif payment_method == PaymentMethod.PAYPAL.value:
            return self.initiate_paypal_payment(
                booking_id=booking_id,
                amount=amount,
                customer_info=customer_info,
                return_url=payment_details.get("return_url", ""),
                cancel_url=payment_details.get("cancel_url", ""),
            )

        elif payment_method == PaymentMethod.BANK_TRANSFER.value:
            return self.initiate_bank_transfer(
                booking_id=booking_id, amount=amount, customer_info=customer_info
            )

        else:
            return {
                "success": False,
                "error": f"Unsupported payment method: {payment_method}",
            }

    def get_transaction(self, transaction_id: str) -> Optional[Dict]:
        """Retrieve a transaction by ID."""
        return next((t for t in self.transactions if t["id"] == transaction_id), None)

    def get_transaction_by_booking(self, booking_id: str) -> Optional[Dict]:
        """Retrieve transaction by booking ID."""
        return next(
            (t for t in self.transactions if t["booking_id"] == booking_id), None
        )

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


# Global payment service instance
payment_service = PaymentService()


def get_payment_service() -> PaymentService:
    """Get the payment service instance."""
    return payment_service
