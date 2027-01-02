"""
Unit tests for the payment provider integrations.
Author: Cavin Otieno
Tests: M-Pesa, Stripe, PayPal and bank transfer providers.
"""

import base64
import hashlib
import hmac
import json
import os
import socket
import sys
import time
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.payments import PaymentService
from scripts.providers import PROVIDER_NAMES, get_provider
from scripts.providers.bank import BankTransferProvider
from scripts.providers.base import (
    DEFAULT_FX_RATE,
    basic_auth_header,
    generate_timestamp,
    kes_to_usd,
)
from scripts.providers.mpesa import MpesaProvider, build_password
from scripts.providers.paypal import PayPalProvider, find_approve_link
from scripts.providers.stripe import StripeProvider, verify_signature

#: Every environment variable the providers read.
PROVIDER_ENV_VARS = [
    "MPESA_CONSUMER_KEY",
    "MPESA_CONSUMER_SECRET",
    "MPESA_SHORTCODE",
    "MPESA_PASSKEY",
    "MPESA_CALLBACK_URL",
    "MPESA_ENVIRONMENT",
    "MPESA_TRANSACTION_TYPE",
    "MPESA_PARTY_B",
    "STRIPE_API_KEY",
    "STRIPE_WEBHOOK_SECRET",
    "STRIPE_PUBLISHABLE_KEY",
    "STRIPE_CURRENCY",
    "PAYPAL_CLIENT_ID",
    "PAYPAL_CLIENT_SECRET",
    "PAYPAL_MODE",
    "PAYPAL_CURRENCY",
    "BANK_NAME",
    "BANK_ACCOUNT_NAME",
    "BANK_ACCOUNT_NUMBER",
    "BANK_SWIFT_CODE",
    "BANK_WEBHOOK_SECRET",
    "PAYMENT_FX_RATE_KES_TO_USD",
    "PAYMENT_RETURN_BASE_URL",
    "PAYMENT_CANCEL_BASE_URL",
]

MPESA_ENV = {
    "MPESA_CONSUMER_KEY": "consumer-key",
    "MPESA_CONSUMER_SECRET": "consumer-secret",
    "MPESA_SHORTCODE": "174379",
    "MPESA_PASSKEY": "passkey",
    "MPESA_CALLBACK_URL": "https://hotel.example/api/payments/webhook/mpesa",
}

STRIPE_ENV = {
    "STRIPE_API_KEY": "sk_test_key",
    "STRIPE_WEBHOOK_SECRET": "whsec_test_secret",
}

PAYPAL_ENV = {
    "PAYPAL_CLIENT_ID": "client-id",
    "PAYPAL_CLIENT_SECRET": "client-secret",
}

BANK_ENV = {
    "BANK_NAME": "Equity Bank Kenya",
    "BANK_ACCOUNT_NAME": "Sarova Hilltop Hotel",
    "BANK_ACCOUNT_NUMBER": "1001234567890",
}


class FakeResponse:
    """A minimal stand in for a requests response."""

    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def json(self):
        return self.payload


@pytest.fixture(autouse=True)
def clean_provider_env(monkeypatch):
    """Remove every provider variable so a test starts from a clean state."""
    for name in PROVIDER_ENV_VARS:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    """Make sure a test never opens a network connection."""

    def guard(*args, **kwargs):
        raise RuntimeError("A test tried to open a network connection")

    monkeypatch.setattr(socket.socket, "connect", guard)


def build_request(amount=45000, **overrides):
    """Build a payment request for the tests."""
    from scripts.providers.base import PaymentRequest

    payload = {
        "booking_id": "BK-2026-0001",
        "amount": amount,
        "currency": "KES",
        "payment_details": {"phone": "254712345678"},
        "customer_info": {
            "name": "Cavin Otieno",
            "email": "cavin.otieno012@gmail.com",
            "phone": "254712345678",
        },
        "booking_reference": "SRV-2026-0001",
    }
    payload.update(overrides)
    return PaymentRequest(**payload)


class TestProviderConfiguration:
    """Every provider knows whether it is able to reach its provider."""

    def test_no_provider_is_configured_without_environment(self):
        for name in PROVIDER_NAMES:
            provider = get_provider(name, env={})
            assert provider.is_configured() is False
            assert provider.missing_variables()

    def test_mpesa_is_configured_with_its_variables(self):
        provider = get_provider("mpesa", env=MPESA_ENV)
        assert provider.is_configured() is True
        assert provider.missing_variables() == []

    def test_stripe_is_configured_with_its_variables(self):
        provider = get_provider("credit_card", env=STRIPE_ENV)
        assert provider.is_configured() is True

    def test_paypal_is_configured_with_its_variables(self):
        provider = get_provider("paypal", env=PAYPAL_ENV)
        assert provider.is_configured() is True

    def test_bank_is_configured_with_its_variables(self):
        provider = get_provider("bank_transfer", env=BANK_ENV)
        assert provider.is_configured() is True

    def test_a_missing_variable_keeps_the_provider_unconfigured(self):
        incomplete = dict(MPESA_ENV)
        del incomplete["MPESA_PASSKEY"]
        provider = get_provider("mpesa", env=incomplete)
        assert provider.is_configured() is False
        assert provider.missing_variables() == ["MPESA_PASSKEY"]

    def test_unconfigured_providers_return_a_simulated_result(self):
        for name in PROVIDER_NAMES:
            provider = get_provider(name, env={})
            result = provider.initiate(build_request())
            assert result.provider == "simulation"
            assert result.live is False
            assert result.message
            assert result.success is True


class TestProviderFactory:
    """The factory resolves a payment method to its provider."""

    def test_factory_returns_the_expected_provider(self):
        assert isinstance(get_provider("mpesa", env={}), MpesaProvider)
        assert isinstance(get_provider("credit_card", env={}), StripeProvider)
        assert isinstance(get_provider("paypal", env={}), PayPalProvider)
        assert isinstance(get_provider("bank_transfer", env={}), BankTransferProvider)

    def test_provider_names_list_the_four_methods(self):
        assert set(PROVIDER_NAMES) == {
            "mpesa",
            "credit_card",
            "paypal",
            "bank_transfer",
        }

    def test_factory_rejects_an_unknown_method(self):
        with pytest.raises(ValueError):
            get_provider("carrier_pigeon", env={})

    def test_factory_reads_the_environment_it_is_given(self):
        provider = get_provider("mpesa", env=MPESA_ENV)
        assert provider.get_env("MPESA_SHORTCODE") == "174379"


class TestMpesaProvider:
    """The Daraja integration builds the credentials it needs."""

    def test_password_is_the_base64_of_shortcode_passkey_and_timestamp(self):
        password = build_password("174379", "passkey", "20260102182019")
        expected = base64.b64encode(b"174379passkey20260102182019").decode("utf-8")
        assert password == expected

    def test_timestamp_is_generated_in_nairobi_time(self):
        moment = datetime(2026, 1, 2, 18, 20, 19, tzinfo=ZoneInfo("Africa/Nairobi"))
        assert generate_timestamp(moment) == "20260102182019"

    def test_timestamp_converts_a_utc_moment_to_nairobi_time(self):
        moment = datetime(2026, 1, 2, 15, 20, 19, tzinfo=ZoneInfo("UTC"))
        assert generate_timestamp(moment) == "20260102182019"

    def test_provider_builds_the_password_with_its_own_credentials(self):
        provider = get_provider("mpesa", env=MPESA_ENV)
        assert provider.password("20260102182019") == build_password(
            "174379", "passkey", "20260102182019"
        )

    def test_stk_push_uses_the_daraja_payload(self):
        provider = get_provider("mpesa", env=MPESA_ENV)
        with (
            patch(
                "scripts.providers.mpesa.requests.get",
                return_value=FakeResponse({"access_token": "daraja-token"}),
            ),
            patch(
                "scripts.providers.mpesa.requests.post",
                return_value=FakeResponse(
                    {"ResponseCode": "0", "CheckoutRequestID": "ws_CO_123"}
                ),
            ) as mock_post,
        ):
            result = provider.initiate(build_request())

        assert result.success is True
        assert result.live is True
        assert result.provider == "mpesa"
        assert result.transaction_updates["checkout_request_id"] == "ws_CO_123"

        payload = mock_post.call_args.kwargs["json"]
        assert payload["BusinessShortCode"] == "174379"
        assert payload["TransactionType"] == "CustomerPayBillOnline"
        assert payload["PartyA"] == "254712345678"
        assert payload["PhoneNumber"] == "254712345678"
        assert payload["PartyB"] == "174379"
        assert payload["CallBackURL"] == MPESA_ENV["MPESA_CALLBACK_URL"]
        assert payload["Password"] == build_password(
            "174379", "passkey", payload["Timestamp"]
        )

    def test_stk_push_charges_the_kes_amount_without_conversion(self):
        provider = get_provider(
            "mpesa", env={**MPESA_ENV, "PAYMENT_FX_RATE_KES_TO_USD": "0.01"}
        )
        with (
            patch(
                "scripts.providers.mpesa.requests.get",
                return_value=FakeResponse({"access_token": "daraja-token"}),
            ),
            patch(
                "scripts.providers.mpesa.requests.post",
                return_value=FakeResponse(
                    {"ResponseCode": "0", "CheckoutRequestID": "ws_CO_123"}
                ),
            ) as mock_post,
        ):
            provider.initiate(build_request(amount=45000))

        assert mock_post.call_args.kwargs["json"]["Amount"] == 45000

    def test_stk_push_reports_a_rejected_request(self):
        provider = get_provider("mpesa", env=MPESA_ENV)
        with (
            patch(
                "scripts.providers.mpesa.requests.get",
                return_value=FakeResponse({"access_token": "daraja-token"}),
            ),
            patch(
                "scripts.providers.mpesa.requests.post",
                return_value=FakeResponse(
                    {"ResponseCode": "1", "ResponseDescription": "Insufficient funds"}
                ),
            ),
        ):
            result = provider.initiate(build_request())

        assert result.success is False
        assert "Insufficient funds" in result.error

    def test_callback_with_result_code_zero_is_completed(self):
        provider = get_provider("mpesa", env=MPESA_ENV)
        body = {
            "ResultCode": 0,
            "CheckoutRequestID": "ws_CO_123",
            "Amount": 45000,
            "ReceiptNumber": "QJG1234ABCD",
            "TransactionDate": "2026-01-02T18:20:19",
        }
        event = provider.parse_webhook(body)

        assert event.status == "completed"
        assert event.reference == "ws_CO_123"
        assert event.amount == 45000
        assert event.receipt_number == "QJG1234ABCD"

    def test_callback_with_a_failing_result_code_is_failed(self):
        provider = get_provider("mpesa", env=MPESA_ENV)
        body = {
            "ResultCode": 1032,
            "CheckoutRequestID": "ws_CO_123",
            "Amount": 45000,
        }
        event = provider.parse_webhook(body)

        assert event.status == "failed"
        assert event.reference == "ws_CO_123"

    def test_callback_accepts_a_body_sent_as_json(self):
        provider = get_provider("mpesa", env=MPESA_ENV)
        body = json.dumps(
            {"ResultCode": 0, "CheckoutRequestID": "ws_CO_123", "Amount": 45000}
        )
        event = provider.parse_webhook(body)

        assert event.status == "completed"
        assert event.amount == 45000

    def test_callback_of_an_unknown_checkout_request_is_rejected(self):
        provider = get_provider("mpesa", env=MPESA_ENV)
        provider.register_reference("ws_CO_known")
        body = {"ResultCode": 0, "CheckoutRequestID": "ws_CO_other"}

        assert provider.verify_webhook({}, body) is False
        assert (
            provider.verify_webhook(
                {}, {"ResultCode": 0, "CheckoutRequestID": "ws_CO_known"}
            )
            is True
        )

    def test_status_query_reports_the_provider_result(self):
        provider = get_provider("mpesa", env=MPESA_ENV)
        with patch(
            "scripts.providers.mpesa.requests.get",
            side_effect=[
                FakeResponse({"access_token": "daraja-token"}),
                FakeResponse(
                    {
                        "ResultCode": "0",
                        "Amount": 45000,
                        "ReceiptNumber": "QJG1234ABCD",
                    }
                ),
            ],
        ):
            status = provider.query_status("ws_CO_123")

        assert status["success"] is True
        assert status["status"] == "completed"
        assert status["receipt_number"] == "QJG1234ABCD"


class TestStripeProvider:
    """The Stripe integration creates a hosted Checkout Session."""

    def test_checkout_session_is_created_with_a_form_encoded_body(self):
        provider = get_provider("credit_card", env=STRIPE_ENV)
        with patch(
            "scripts.providers.stripe.requests.post",
            return_value=FakeResponse(
                {
                    "id": "cs_test_123",
                    "url": "https://checkout.stripe.com/c/pay/cs_test_123",
                }
            ),
        ) as mock_post:
            result = provider.initiate(
                build_request(
                    return_url="https://hotel.example/return",
                    cancel_url="https://hotel.example/cancel",
                )
            )

        assert result.success is True
        assert result.live is True
        assert result.provider == "stripe"
        assert result.redirect_url == "https://checkout.stripe.com/c/pay/cs_test_123"
        assert result.transaction_updates["checkout_session_id"] == "cs_test_123"

        call = mock_post.call_args
        assert call.args[0] == "https://api.stripe.com/v1/checkout/sessions"
        assert "json" not in call.kwargs
        body = call.kwargs["data"]
        assert body["mode"] == "payment"
        assert body["client_reference_id"] == "BK-2026-0001"
        assert body["metadata[booking_id]"] == "BK-2026-0001"
        assert body["success_url"] == "https://hotel.example/return"
        assert body["cancel_url"] == "https://hotel.example/cancel"
        assert body["line_items[0][price_data][currency]"] == "usd"
        assert body["line_items[0][quantity]"] == 1
        assert (
            call.kwargs["headers"]["Content-Type"]
            == "application/x-www-form-urlencoded"
        )

    def test_checkout_session_charges_the_converted_amount(self):
        provider = get_provider(
            "credit_card", env={**STRIPE_ENV, "PAYMENT_FX_RATE_KES_TO_USD": "0.0077"}
        )
        with patch(
            "scripts.providers.stripe.requests.post",
            return_value=FakeResponse({"id": "cs_test_123", "url": "https://pay"}),
        ) as mock_post:
            provider.initiate(build_request(amount=45000))

        body = mock_post.call_args.kwargs["data"]
        assert body["line_items[0][price_data][unit_amount]"] == 34650

    def test_urls_are_omitted_when_they_cannot_be_resolved(self):
        provider = get_provider("credit_card", env=STRIPE_ENV)
        with patch(
            "scripts.providers.stripe.requests.post",
            return_value=FakeResponse({"id": "cs_test_123", "url": "https://pay"}),
        ) as mock_post:
            provider.initiate(build_request())

        body = mock_post.call_args.kwargs["data"]
        assert "success_url" not in body
        assert "cancel_url" not in body

    def test_urls_fall_back_to_the_configured_base_urls(self):
        provider = get_provider(
            "credit_card",
            env={
                **STRIPE_ENV,
                "PAYMENT_RETURN_BASE_URL": "https://hotel.example/paid",
                "PAYMENT_CANCEL_BASE_URL": "https://hotel.example/cancelled",
            },
        )
        with patch(
            "scripts.providers.stripe.requests.post",
            return_value=FakeResponse({"id": "cs_test_123", "url": "https://pay"}),
        ) as mock_post:
            provider.initiate(build_request())

        body = mock_post.call_args.kwargs["data"]
        assert body["success_url"] == "https://hotel.example/paid"
        assert body["cancel_url"] == "https://hotel.example/cancelled"

    def test_signature_of_a_correctly_signed_payload_is_accepted(self):
        payload = '{"id":"evt_1","type":"checkout.session.completed"}'
        timestamp = int(time.time())
        secret = "whsec_test_secret"
        signature = hmac.new(
            secret.encode("utf-8"),
            f"{timestamp}.".encode("utf-8") + payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        header = f"t={timestamp},v1={signature}"

        assert verify_signature(payload, header, secret) is True
        provider = get_provider("credit_card", env=STRIPE_ENV)
        assert provider.verify_webhook({"Stripe-Signature": header}, payload) is True

    def test_signature_of_a_tampered_payload_is_rejected(self):
        payload = '{"id":"evt_1","type":"checkout.session.completed"}'
        timestamp = int(time.time())
        secret = "whsec_test_secret"
        signature = hmac.new(
            secret.encode("utf-8"),
            f"{timestamp}.".encode("utf-8") + payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        header = f"t={timestamp},v1={signature}"

        assert verify_signature(payload + " tampered", header, secret) is False

    def test_signature_with_a_wrong_secret_is_rejected(self):
        payload = '{"id":"evt_1"}'
        timestamp = int(time.time())
        signature = hmac.new(
            b"whsec_other_secret",
            f"{timestamp}.".encode("utf-8") + payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        header = f"t={timestamp},v1={signature}"

        assert verify_signature(payload, header, "whsec_test_secret") is False

    def test_signature_with_a_stale_timestamp_is_rejected(self):
        payload = '{"id":"evt_1"}'
        timestamp = int(time.time()) - 400
        secret = "whsec_test_secret"
        signature = hmac.new(
            secret.encode("utf-8"),
            f"{timestamp}.".encode("utf-8") + payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        header = f"t={timestamp},v1={signature}"

        assert verify_signature(payload, header, secret) is False

    def test_completed_checkout_session_is_parsed(self):
        provider = get_provider("credit_card", env=STRIPE_ENV)
        body = {
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_test_123",
                    "client_reference_id": "BK-2026-0001",
                    "amount_total": 34700,
                    "payment_status": "paid",
                    "payment_intent": "pi_test_123",
                }
            },
        }
        event = provider.parse_webhook(body)

        assert event.status == "completed"
        assert event.reference == "cs_test_123"
        assert event.amount == 347.0
        assert event.receipt_number == "pi_test_123"


class TestPayPalProvider:
    """The PayPal integration creates and captures orders."""

    def test_approve_link_is_extracted_from_the_order(self):
        order = {
            "id": "ORDER-123",
            "status": "CREATED",
            "links": [
                {
                    "href": "https://www.sandbox.paypal.com/checkoutnow?token=ORDER-123",
                    "rel": "self",
                    "method": "GET",
                },
                {
                    "href": "https://www.sandbox.paypal.com/approve/ORDER-123",
                    "rel": "approve",
                    "method": "GET",
                },
            ],
        }

        assert find_approve_link(order) == (
            "https://www.sandbox.paypal.com/approve/ORDER-123"
        )

    def test_order_without_an_approve_link_returns_an_empty_string(self):
        assert find_approve_link({"id": "ORDER-123", "links": []}) == ""

    def test_order_is_created_with_the_intent_and_the_amount(self):
        provider = get_provider("paypal", env=PAYPAL_ENV)
        with patch(
            "scripts.providers.paypal.requests.post",
            side_effect=[
                FakeResponse({"access_token": "paypal-token"}),
                FakeResponse(
                    {
                        "id": "ORDER-123",
                        "status": "CREATED",
                        "links": [
                            {
                                "href": "https://www.sandbox.paypal.com/approve/ORDER-123",
                                "rel": "approve",
                            }
                        ],
                    }
                ),
            ],
        ) as mock_post:
            result = provider.initiate(
                build_request(
                    return_url="https://hotel.example/return",
                    cancel_url="https://hotel.example/cancel",
                )
            )

        assert result.success is True
        assert result.live is True
        assert result.provider == "paypal"
        assert result.redirect_url == (
            "https://www.sandbox.paypal.com/approve/ORDER-123"
        )
        assert result.transaction_updates["paypal_order_id"] == "ORDER-123"

        payload = mock_post.call_args.kwargs["json"]
        assert payload["intent"] == "CAPTURE"
        assert payload["purchase_units"][0]["amount"]["currency_code"] == "USD"
        assert payload["purchase_units"][0]["amount"]["value"] == "346.50"
        assert payload["application_context"]["return_url"] == (
            "https://hotel.example/return"
        )
        assert payload["application_context"]["cancel_url"] == (
            "https://hotel.example/cancel"
        )

    def test_webhook_signature_is_confirmed_with_paypal(self):
        provider = get_provider("paypal", env=PAYPAL_ENV)
        body = {"event_type": "PAYMENT.CAPTURE.COMPLETED", "resource": {"id": "CAP-1"}}
        headers = {
            "paypal-auth-algo": "SHA256withRSA",
            "paypal-cert-url": "https://api.paypal.com/cert.pem",
            "paypal-transmission-id": "transmission-1",
            "paypal-transmission-sig": "signature-1",
            "paypal-webhook-id": "webhook-1",
        }

        with patch(
            "scripts.providers.paypal.requests.post",
            side_effect=[
                FakeResponse({"access_token": "paypal-token"}),
                FakeResponse({"verification_status": "SUCCESS"}),
            ],
        ) as mock_post:
            assert provider.verify_webhook(headers, body) is True

        payload = mock_post.call_args.kwargs["json"]
        assert payload["transmission_id"] == "transmission-1"
        assert payload["webhook_id"] == "webhook-1"
        assert payload["webhook_event"] == body

    def test_webhook_signature_rejected_by_paypal_is_refused(self):
        provider = get_provider("paypal", env=PAYPAL_ENV)
        with patch(
            "scripts.providers.paypal.requests.post",
            side_effect=[
                FakeResponse({"access_token": "paypal-token"}),
                FakeResponse({"verification_status": "FAILURE"}),
            ],
        ):
            assert provider.verify_webhook({}, {"event_type": "X"}) is False

    def test_captured_payment_is_parsed(self):
        provider = get_provider("paypal", env=PAYPAL_ENV)
        body = {
            "event_type": "PAYMENT.CAPTURE.COMPLETED",
            "resource": {
                "id": "CAP-1",
                "amount": {"value": "346.50", "currency_code": "USD"},
                "supplementary_data": {"related_ids": {"order_id": "ORDER-123"}},
            },
        }
        event = provider.parse_webhook(body)

        assert event.status == "completed"
        assert event.reference == "ORDER-123"
        assert event.amount == 346.5
        assert event.receipt_number == "CAP-1"


class TestBankTransferProvider:
    """The bank transfer provider quotes a reference and confirms callbacks."""

    def test_reference_is_generated_for_every_transfer(self):
        provider = get_provider("bank_transfer", env=BANK_ENV)
        first = provider.generate_reference("BK-2026-0001")
        second = provider.generate_reference("BK-2026-0001")

        assert first != second
        assert first.startswith("BT")

    def test_details_use_the_configured_account(self):
        provider = get_provider("bank_transfer", env=BANK_ENV)
        details = provider.bank_details("BT-REFERENCE")

        assert details["bank_name"] == "Equity Bank Kenya"
        assert details["account_name"] == "Sarova Hilltop Hotel"
        assert details["account_number"] == "1001234567890"
        assert details["reference"] == "BT-REFERENCE"

    def test_webhook_with_the_wrong_shared_secret_is_rejected(self):
        provider = get_provider(
            "bank_transfer", env={**BANK_ENV, "BANK_WEBHOOK_SECRET": "right-secret"}
        )
        body = {"reference": "BT-REFERENCE", "status": "completed"}

        assert (
            provider.verify_webhook({"X-Webhook-Secret": "wrong-secret"}, body) is False
        )

    def test_webhook_with_the_right_shared_secret_is_accepted(self):
        provider = get_provider(
            "bank_transfer", env={**BANK_ENV, "BANK_WEBHOOK_SECRET": "right-secret"}
        )
        body = {"reference": "BT-REFERENCE", "status": "completed"}

        assert (
            provider.verify_webhook({"X-Webhook-Secret": "right-secret"}, body) is True
        )

    def test_webhook_without_a_secret_is_rejected(self):
        provider = get_provider("bank_transfer", env=BANK_ENV)
        body = {"reference": "BT-REFERENCE", "status": "completed"}

        assert (
            provider.verify_webhook({"X-Webhook-Secret": "right-secret"}, body) is False
        )

    def test_callback_is_parsed_into_a_status_event(self):
        provider = get_provider("bank_transfer", env=BANK_ENV)
        body = {
            "reference": "BT-REFERENCE",
            "status": "completed",
            "receipt_number": "RCPT-9",
        }
        event = provider.parse_webhook(body)

        assert event.reference == "BT-REFERENCE"
        assert event.status == "completed"
        assert event.receipt_number == "RCPT-9"


class TestLiveProviderCalls:
    """The service drives the real provider calls when credentials exist."""

    def test_mpesa_uses_the_sandbox_base_url_by_default(self):
        provider = get_provider("mpesa", env=MPESA_ENV)
        assert provider.base_url == "https://sandbox.safaricom.co.ke"

    def test_mpesa_uses_the_live_base_url_in_live_mode(self):
        provider = get_provider("mpesa", env={**MPESA_ENV, "MPESA_ENVIRONMENT": "live"})
        assert provider.base_url == "https://api.safariscom.co.ke"

    def test_paypal_uses_the_sandbox_base_url_by_default(self):
        provider = get_provider("paypal", env=PAYPAL_ENV)
        assert provider.base_url == "https://api-m.sandbox.paypal.com"

    def test_paypal_uses_the_live_base_url_in_live_mode(self):
        provider = get_provider("paypal", env={**PAYPAL_ENV, "PAYPAL_MODE": "live"})
        assert provider.base_url == "https://api-m.paypal.com"

    def test_mpesa_status_check_asks_the_provider(self, service, monkeypatch):
        for name, value in MPESA_ENV.items():
            monkeypatch.setenv(name, value)

        with (
            patch(
                "scripts.providers.mpesa.requests.get",
                return_value=FakeResponse({"access_token": "daraja-token"}),
            ),
            patch(
                "scripts.providers.mpesa.requests.post",
                return_value=FakeResponse(
                    {"ResponseCode": "0", "CheckoutRequestID": "ws_CO_123"}
                ),
            ),
        ):
            result = service.process_payment(
                booking_id="BK-2026-0001",
                amount=45000,
                payment_method="mpesa",
                payment_details={"phone": "254712345678"},
                customer_info={},
            )

        with patch(
            "scripts.providers.mpesa.requests.get",
            side_effect=[
                FakeResponse({"access_token": "daraja-token"}),
                FakeResponse(
                    {
                        "ResultCode": "0",
                        "Amount": 45000,
                        "ReceiptNumber": "QJG1234ABCD",
                    }
                ),
            ],
        ):
            status = service.check_mpesa_payment_status(result["checkout_request_id"])

        assert status["success"] is True
        assert status["status"] == "completed"
        assert status["receipt_number"] == "QJG1234ABCD"

        transaction = service.get_transaction(result["transaction_id"])
        assert transaction["status"] == "completed"
        assert transaction["receipt_number"] == "QJG1234ABCD"

    def test_paypal_execution_captures_the_order(self, service, monkeypatch):
        for name, value in PAYPAL_ENV.items():
            monkeypatch.setenv(name, value)

        with patch(
            "scripts.providers.paypal.requests.post",
            side_effect=[
                FakeResponse({"access_token": "paypal-token"}),
                FakeResponse(
                    {
                        "id": "ORDER-123",
                        "status": "CREATED",
                        "links": [
                            {
                                "href": "https://paypal.test/approve/ORDER-123",
                                "rel": "approve",
                            }
                        ],
                    }
                ),
            ],
        ):
            result = service.process_payment(
                booking_id="BK-2026-0001",
                amount=45000,
                payment_method="paypal",
                payment_details={},
                customer_info={},
            )

        assert result["paypal_order_id"] == "ORDER-123"
        assert result["checkout_url"] == "https://paypal.test/approve/ORDER-123"
        assert result["live"] is True

        with patch(
            "scripts.providers.paypal.requests.post",
            side_effect=[
                FakeResponse({"access_token": "paypal-token"}),
                FakeResponse(
                    {
                        "id": "ORDER-123",
                        "status": "COMPLETED",
                        "purchase_units": [
                            {
                                "payments": {
                                    "captures": [
                                        {
                                            "id": "CAP-1",
                                            "status": "COMPLETED",
                                            "amount": {"value": "346.50"},
                                        }
                                    ]
                                }
                            }
                        ],
                    }
                ),
            ],
        ):
            execution = service.execute_paypal_payment("ORDER-123", "PAYER-1")

        assert execution["success"] is True
        assert execution["status"] == "completed"

        transaction = service.get_transaction(result["transaction_id"])
        assert transaction["status"] == "completed"
        assert transaction["metadata"]["paypal_capture_id"] == "CAP-1"

    def test_stripe_errors_never_leak_the_api_key(self):
        provider = get_provider("credit_card", env=STRIPE_ENV)
        with patch(
            "scripts.providers.stripe.requests.post",
            side_effect=RuntimeError("boom sk_test_key"),
        ):
            result = provider.initiate(build_request())

        assert result.success is False
        assert "sk_test_key" not in result.error
        assert "boom" in result.error

    def test_mpesa_errors_never_leak_the_passkey(self):
        provider = get_provider("mpesa", env=MPESA_ENV)
        with patch(
            "scripts.providers.mpesa.requests.get",
            side_effect=RuntimeError("boom passkey"),
        ):
            result = provider.initiate(build_request())

        assert result.success is False
        assert "passkey" not in result.error


class TestCurrencyConversion:
    """The shilling to dollar conversion follows the configured rate."""

    def test_conversion_applies_the_configured_rate(self):
        assert kes_to_usd(1000, rate=0.0077) == 7.7
        assert kes_to_usd(1000, rate=0.01) == 10.0

    def test_conversion_reads_the_rate_from_the_environment(self):
        assert kes_to_usd(1000, env={"PAYMENT_FX_RATE_KES_TO_USD": "0.008"}) == 8.0

    def test_conversion_falls_back_to_the_default_rate(self):
        assert kes_to_usd(1000, env={}) == round(1000 * DEFAULT_FX_RATE, 2)

    def test_stripe_and_paypal_convert_the_amount(self):
        stripe = get_provider(
            "credit_card", env={**STRIPE_ENV, "PAYMENT_FX_RATE_KES_TO_USD": "0.01"}
        )
        with patch(
            "scripts.providers.stripe.requests.post",
            return_value=FakeResponse({"id": "cs_test_123", "url": "https://pay"}),
        ) as mock_post:
            stripe.initiate(build_request(amount=45000))
        assert (
            mock_post.call_args.kwargs["data"]["line_items[0][price_data][unit_amount]"]
            == 45000
        )

    def test_mpesa_never_converts_the_amount(self):
        provider = get_provider(
            "mpesa", env={**MPESA_ENV, "PAYMENT_FX_RATE_KES_TO_USD": "0.01"}
        )
        with (
            patch(
                "scripts.providers.mpesa.requests.get",
                return_value=FakeResponse({"access_token": "daraja-token"}),
            ),
            patch(
                "scripts.providers.mpesa.requests.post",
                return_value=FakeResponse(
                    {"ResponseCode": "0", "CheckoutRequestID": "ws_CO_123"}
                ),
            ) as mock_post,
        ):
            provider.initiate(build_request(amount=45000))
        assert mock_post.call_args.kwargs["json"]["Amount"] == 45000


class TestSharedHelpers:
    """The helpers shared by the providers behave as documented."""

    def test_basic_auth_header_encodes_the_credentials(self):
        header = basic_auth_header("consumer-key", "consumer-secret")
        expected = base64.b64encode(b"consumer-key:consumer-secret").decode("utf-8")
        assert header == f"Basic {expected}"

    def test_basic_auth_header_of_an_empty_credential(self):
        assert basic_auth_header("", "") == "Basic Og=="


@pytest.fixture
def service(tmp_path, monkeypatch):
    """A payment service that stores its transactions in a temporary folder."""
    monkeypatch.chdir(tmp_path)
    return PaymentService()


class TestPaymentService:
    """The payment service delegates to the providers and records them."""

    def test_process_payment_runs_the_provider(self, service, monkeypatch):
        monkeypatch.setenv("STRIPE_API_KEY", "sk_test_key")
        monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_secret")

        with patch(
            "scripts.providers.stripe.requests.post",
            return_value=FakeResponse(
                {"id": "cs_test_123", "url": "https://checkout.stripe.com/pay"}
            ),
        ):
            result = service.process_payment(
                booking_id="BK-2026-0001",
                amount=45000,
                payment_method="credit_card",
                payment_details={
                    "number": "4111111111111111",
                    "expiry": "12/28",
                    "cvv": "123",
                },
                customer_info={"name": "Cavin Otieno"},
            )

        assert result["success"] is True
        assert result["live"] is True
        assert result["provider"] == "stripe"
        assert result["payment_intent_id"] == "cs_test_123"

    def test_provider_updates_are_merged_into_the_transaction(
        self, service, monkeypatch
    ):
        monkeypatch.setenv("STRIPE_API_KEY", "sk_test_key")
        monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_secret")

        with patch(
            "scripts.providers.stripe.requests.post",
            return_value=FakeResponse(
                {"id": "cs_test_123", "url": "https://checkout.stripe.com/pay"}
            ),
        ):
            result = service.process_payment(
                booking_id="BK-2026-0001",
                amount=45000,
                payment_method="credit_card",
                payment_details={
                    "number": "4111111111111111",
                    "expiry": "12/28",
                    "cvv": "123",
                },
                customer_info={"name": "Cavin Otieno"},
            )

        transaction = service.get_transaction(result["transaction_id"])
        assert transaction["provider_reference"] == "cs_test_123"
        assert transaction["provider"] == "stripe"
        assert transaction["live"] is True
        assert transaction["fx_rate"] == DEFAULT_FX_RATE
        assert transaction["metadata"]["card_last_four"] == "1111"
        assert transaction["status"] == "processing"

    def test_mpesa_transaction_records_the_checkout_request_id(self, service):
        result = service.process_payment(
            booking_id="BK-2026-0001",
            amount=45000,
            payment_method="mpesa",
            payment_details={"phone": "254712345678"},
            customer_info={"name": "Cavin Otieno"},
        )

        transaction = service.get_transaction(result["transaction_id"])
        assert transaction["checkout_request_id"] == result["checkout_request_id"]
        assert transaction["provider_reference"] == result["checkout_request_id"]

    def test_unsupported_payment_method_is_rejected(self, service):
        result = service.process_payment(
            booking_id="BK-2026-0001",
            amount=45000,
            payment_method="carrier_pigeon",
            payment_details={},
            customer_info={},
        )

        assert result["success"] is False
        assert "Unsupported payment method" in result["error"]

    def test_invalid_mpesa_phone_number_is_rejected(self, service):
        result = service.process_payment(
            booking_id="BK-2026-0001",
            amount=45000,
            payment_method="mpesa",
            payment_details={"phone": "not-a-number"},
            customer_info={},
        )

        assert result["success"] is False
        assert "Invalid phone number" in result["error"]

    def test_bank_transfer_records_the_reference_and_the_details(self, service):
        result = service.process_payment(
            booking_id="BK-2026-0001",
            amount=45000,
            payment_method="bank_transfer",
            payment_details={},
            customer_info={},
        )

        transaction = service.get_transaction(result["transaction_id"])
        assert transaction["provider_reference"] == result["bank_details"]["reference"]
        assert result["bank_details"]["reference"].startswith("BT")

    def test_webhook_helpers_delegate_to_the_provider(self, service):
        from scripts.payments import parse_payment_webhook, verify_payment_webhook

        body = {
            "ResultCode": 0,
            "CheckoutRequestID": "ws_CO_123",
            "Amount": 45000,
            "ReceiptNumber": "QJG1234ABCD",
        }
        provider = get_provider("mpesa", env=MPESA_ENV)
        provider.register_reference("ws_CO_123")

        assert verify_payment_webhook("mpesa", {}, body) is True
        event = parse_payment_webhook("mpesa", body)
        assert event["status"] == "completed"
        assert event["reference"] == "ws_CO_123"

    def test_webhook_updates_the_matching_transaction(self, service):
        result = service.process_payment(
            booking_id="BK-2026-0001",
            amount=45000,
            payment_method="mpesa",
            payment_details={"phone": "254712345678"},
            customer_info={},
        )
        provider = get_provider("mpesa", env=MPESA_ENV)
        provider.register_reference(result["checkout_request_id"])

        outcome = service.apply_payment_webhook(
            "mpesa",
            {},
            {
                "ResultCode": 0,
                "CheckoutRequestID": result["checkout_request_id"],
                "Amount": 45000,
                "ReceiptNumber": "QJG1234ABCD",
            },
        )

        assert outcome["success"] is True
        transaction = service.get_transaction(result["transaction_id"])
        assert transaction["status"] == "completed"
        assert transaction["receipt_number"] == "QJG1234ABCD"
