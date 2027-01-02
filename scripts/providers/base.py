"""
Shared building blocks for the payment provider integrations.
Author: Cavin Otieno
Description: Defines the provider interface, the request, result and webhook
             objects plus the helpers shared by the M-Pesa, Stripe, PayPal and
             bank transfer providers.
"""

import base64
import logging
import os
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Dict, Iterable, List, Mapping, Optional, Set
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)

#: Environment variable holding the Kenyan shilling to US dollar rate.
FX_RATE_ENV_VAR = "PAYMENT_FX_RATE_KES_TO_USD"

#: Rate applied when the environment does not configure one.
DEFAULT_FX_RATE = 0.0077

#: Time zone the Safaricom Daraja timestamp is expressed in.
NAIROBI_TIMEZONE = "Africa/Nairobi"

#: Webhook states shared by every provider.
STATUS_COMPLETED = "completed"
STATUS_FAILED = "failed"
STATUS_PENDING = "pending"

#: Provider name used when no real provider was reached.
SIMULATION_PROVIDER = "simulation"


@dataclass
class PaymentRequest:
    """A payment request handed to a provider."""

    booking_id: str
    amount: float
    currency: str = "KES"
    payment_details: Dict[str, Any] = field(default_factory=dict)
    customer_info: Dict[str, Any] = field(default_factory=dict)
    return_url: str = ""
    cancel_url: str = ""
    booking_reference: str = ""


@dataclass
class ProviderResult:
    """The outcome of a provider call."""

    success: bool
    error: str = ""
    message: str = ""
    instructions: Dict[str, str] = field(default_factory=dict)
    redirect_url: str = ""
    provider: str = SIMULATION_PROVIDER
    live: bool = False
    transaction_updates: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Return the result as a plain dictionary."""
        return asdict(self)


@dataclass
class WebhookEvent:
    """A status event parsed from a provider callback."""

    reference: str
    status: str
    amount: float = 0.0
    receipt_number: str = ""
    raw: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Return the event as a plain dictionary."""
        return asdict(self)


def basic_auth_header(username: str, password: str) -> str:
    """
    Build an HTTP Basic authorization header value.

    Args:
        username: The user name or client id
        password: The password or client secret

    Returns:
        The header value, for example "Basic dXNlcjpwYXNz"
    """
    credentials = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode(
        "utf-8"
    )
    return f"Basic {credentials}"


def generate_timestamp(
    moment: Optional[datetime] = None, tz_name: str = NAIROBI_TIMEZONE
) -> str:
    """
    Return a time stamp formatted as YYYYMMDDHHmmss.

    Args:
        moment: The moment to format, the current time when omitted
        tz_name: The time zone the stamp is expressed in

    Returns:
        The formatted stamp, for example "20260102182019"
    """
    timezone = ZoneInfo(tz_name)
    if moment is None:
        moment = datetime.now(timezone)
    elif moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone)
    return moment.astimezone(timezone).strftime("%Y%m%d%H%M%S")


def fx_rate(env: Optional[Mapping[str, str]] = None) -> float:
    """
    Return the configured Kenyan shilling to US dollar rate.

    Args:
        env: The environment to read, the process environment when omitted

    Returns:
        The configured rate, the default rate when it is missing or invalid
    """
    source: Mapping[str, str] = os.environ if env is None else env
    raw = str(source.get(FX_RATE_ENV_VAR, "") or "").strip()
    if not raw:
        return DEFAULT_FX_RATE
    try:
        rate = float(raw)
    except ValueError:
        logger.warning(
            "Invalid %s value, falling back to the default rate", FX_RATE_ENV_VAR
        )
        return DEFAULT_FX_RATE
    return rate if rate > 0 else DEFAULT_FX_RATE


def kes_to_usd(
    amount: float,
    rate: Optional[float] = None,
    env: Optional[Mapping[str, str]] = None,
) -> float:
    """
    Convert an amount in Kenyan shillings into US dollars.

    Args:
        amount: The amount in Kenyan shillings
        rate: The rate to apply, the configured rate when omitted
        env: The environment to read the rate from when it is not given

    Returns:
        The converted amount rounded to two decimal places
    """
    applied_rate = fx_rate(env) if rate is None else rate
    return round(float(amount) * applied_rate, 2)


def redact(message: str, secrets: Iterable[str]) -> str:
    """
    Remove secret values from a message before it is shown to a caller.

    Args:
        message: The message to clean
        secrets: The secret values to mask

    Returns:
        The message with every secret replaced by asterisks
    """
    cleaned = str(message)
    for secret in secrets:
        if secret:
            cleaned = cleaned.replace(str(secret), "***")
    return cleaned


class PaymentProvider(ABC):
    """
    Base class every payment provider implements.

    A provider reads its credentials from the environment mapping it was
    created with, which keeps the integrations testable without touching the
    process environment.
    """

    #: Provider name recorded on the transaction.
    name = ""

    #: Payment method the provider serves.
    method = ""

    #: References the application has issued, shared by every instance so a
    #: callback is matched against the transactions we created.
    known_references: Set[str] = set()

    def __init__(self, env: Optional[Mapping[str, str]] = None) -> None:
        self.env: Mapping[str, str] = os.environ if env is None else env

    def get_env(self, key: str, default: str = "") -> str:
        """
        Read a configuration value from the provider environment.

        Args:
            key: The environment variable name
            default: The value returned when the variable is not set

        Returns:
            The trimmed value of the variable
        """
        value = self.env.get(key, default)
        if value is None:
            return default
        return str(value).strip()

    def required_variables(self) -> List[str]:
        """Return the environment variables the provider cannot work without."""
        return []

    def secret_values(self) -> List[str]:
        """Return the configured secrets that must never appear in a message."""
        return []

    def is_configured(self) -> bool:
        """True when every environment variable the provider needs is present."""
        return all(self.get_env(name) for name in self.required_variables())

    def missing_variables(self) -> List[str]:
        """Return the names of the environment variables that are not set."""
        return [name for name in self.required_variables() if not self.get_env(name)]

    def simulation_result(
        self,
        message: str,
        instructions: Optional[Dict[str, str]] = None,
        transaction_updates: Optional[Dict[str, Any]] = None,
    ) -> ProviderResult:
        """
        Build the result returned when the provider is not configured.

        Args:
            message: The sentence shown to the guest
            instructions: The ordered steps shown to the guest
            transaction_updates: The fields merged into the transaction record

        Returns:
            A result flagged as a simulation
        """
        return ProviderResult(
            success=True,
            message=message,
            instructions=instructions or {},
            provider=SIMULATION_PROVIDER,
            live=False,
            transaction_updates=transaction_updates or {},
        )

    def register_reference(self, reference: str) -> None:
        """Remember a provider reference so a callback can be matched."""
        if reference:
            self.known_references.add(str(reference))

    def validation_error(self, error: str) -> ProviderResult:
        """
        Build a failed result for a request that never reached the provider.

        Args:
            error: The message shown to the caller

        Returns:
            A failed result
        """
        return ProviderResult(
            success=False,
            error=error,
            provider=self.name if self.is_configured() else SIMULATION_PROVIDER,
            live=False,
        )

    def error_result(self, error: str, live: bool = True) -> ProviderResult:
        """
        Build a failed result that never carries a secret value.

        Args:
            error: The message shown to the caller
            live: True when a real provider was reached

        Returns:
            A failed result
        """
        return ProviderResult(
            success=False,
            error=redact(error, self.secret_values()),
            provider=self.name,
            live=live,
        )

    @abstractmethod
    def initiate(self, request: PaymentRequest) -> ProviderResult:
        """Start a payment and return the provider result."""

    @abstractmethod
    def verify_webhook(self, headers: Mapping[str, str], body: Any) -> bool:
        """Confirm a callback really came from the provider."""

    @abstractmethod
    def parse_webhook(self, body: Any) -> WebhookEvent:
        """Turn a verified callback into a status event."""
