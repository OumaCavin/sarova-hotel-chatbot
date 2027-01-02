"""
Payment provider integrations for the hotel chatbot.
Author: Cavin Otieno
Description: Exposes the M-Pesa, Stripe, PayPal and bank transfer providers
             behind a single factory used by the payment service.
"""

from typing import Dict, Mapping, Optional, Type

from scripts.providers.bank import BankTransferProvider
from scripts.providers.base import (
    PaymentProvider,
    PaymentRequest,
    ProviderResult,
    WebhookEvent,
)
from scripts.providers.mpesa import MpesaProvider
from scripts.providers.paypal import PayPalProvider
from scripts.providers.stripe import StripeProvider

#: Payment methods the hotel accepts.
PROVIDER_NAMES = ("mpesa", "credit_card", "paypal", "bank_transfer")

#: Provider class registered for every payment method.
PROVIDER_CLASSES: Dict[str, Type[PaymentProvider]] = {
    "mpesa": MpesaProvider,
    "credit_card": StripeProvider,
    "paypal": PayPalProvider,
    "bank_transfer": BankTransferProvider,
}

#: Alternative names accepted for a payment method.
PROVIDER_ALIASES: Dict[str, str] = {
    "stripe": "credit_card",
    "card": "credit_card",
    "bank": "bank_transfer",
}


def get_provider(name: str, env: Optional[Mapping[str, str]] = None) -> PaymentProvider:
    """
    Return the provider that serves a payment method.

    Args:
        name: The payment method, one of PROVIDER_NAMES
        env: The environment the provider reads its credentials from

    Returns:
        The provider instance

    Raises:
        ValueError: When the payment method is not supported
    """
    key = str(name or "").strip().lower()
    key = PROVIDER_ALIASES.get(key, key)
    provider_class = PROVIDER_CLASSES.get(key)
    if provider_class is None:
        raise ValueError(f"Unsupported payment method: {name}")
    return provider_class(env)


__all__ = [
    "BankTransferProvider",
    "MpesaProvider",
    "PROVIDER_ALIASES",
    "PROVIDER_CLASSES",
    "PROVIDER_NAMES",
    "PayPalProvider",
    "PaymentProvider",
    "PaymentRequest",
    "ProviderResult",
    "StripeProvider",
    "WebhookEvent",
    "get_provider",
]
