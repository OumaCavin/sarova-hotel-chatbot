#!/usr/bin/env python3
"""
Smoke test for the Sarova Hilltop Hotel chatbot.

Boots a running instance and exercises every public endpoint so that a
deployment is only considered healthy when the pages render, the concierge
answers, bookings can be created and every payment method can be started.

Usage:
    python scripts/smoke_test.py [--base-url http://127.0.0.1:5000]

The script exits with a non-zero status when any check fails.
"""

import argparse
import json
import random
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

# Each run uses its own date window so repeated runs never exhaust the room
# inventory that the service keeps for a given date range.
OFFSET_DAYS = random.randint(30, 400)
CHECK_IN = (datetime.now() + timedelta(days=OFFSET_DAYS)).strftime("%Y-%m-%d")
CHECK_OUT = (datetime.now() + timedelta(days=OFFSET_DAYS + 3)).strftime("%Y-%m-%d")
INSTANT_CHECK_IN = (datetime.now() + timedelta(days=OFFSET_DAYS + 5)).strftime(
    "%Y-%m-%d"
)
INSTANT_CHECK_OUT = (datetime.now() + timedelta(days=OFFSET_DAYS + 7)).strftime(
    "%Y-%m-%d"
)

results = []

USER_AGENT = (
    "Mozilla/5.0 (compatible; SarovaConciergeTest/1.0; "
    "+https://github.com/OumaCavin/sarova-hotel-chatbot)"
)


def call(base_url, method, path, payload=None):
    """Perform an HTTP request and return (status_code, body)."""
    url = base_url.rstrip("/") + path
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    # Cloudflare's browser integrity check rejects the default Python user
    # agent, so the suite identifies itself with a descriptive agent instead.
    request.add_header("User-Agent", USER_AGENT)
    if data:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001 - report any transport failure
        return 0, "EXCEPTION: %s" % exc


def check(name, base_url, method, path, payload=None, expect=200, validator=None):
    """Run a single check and record the outcome."""
    status, body = call(base_url, method, path, payload)
    detail = ""
    passed = status == expect

    if passed and validator:
        try:
            parsed = json.loads(body)
            passed, detail = validator(parsed)
        except Exception as exc:  # noqa: BLE001
            passed, detail = False, "validator error: %s" % exc

    results.append((name, passed, status, expect, body[:300], detail))
    marker = "PASS" if passed else "FAIL"
    print(
        "  %s  %-44s [%s %s] expected %s %s"
        % (marker, name, status, path, expect, detail)
    )
    return body


def has_keys(*keys):
    """Build a validator that asserts the required keys are present."""

    def _validator(obj):
        missing = [key for key in keys if key not in obj]
        if missing:
            return False, "missing %s" % missing
        return True, ""

    return _validator


def non_empty_response(obj):
    """Validator asserting the concierge returned an answer."""
    response = obj.get("response", "")
    if not response:
        return False, "empty response"
    return True, ""


def four_payment_methods(obj):
    """Validator asserting all four supported payment methods are offered."""
    methods = obj.get("payment_methods", {})
    keys = set(methods.keys()) if isinstance(methods, dict) else set()
    missing = {"mpesa", "credit_card", "paypal", "bank_transfer"} - keys
    if missing:
        return False, "missing %s" % sorted(missing)
    return True, ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:5000",
        help="Base URL of the running instance (default: %(default)s)",
    )
    args = parser.parse_args()
    base = args.base_url

    print("=" * 76)
    print("SMOKE TEST: %s" % base)
    print("=" * 76)

    print("\n-- Pages and health --")
    check(
        "health endpoint",
        base,
        "GET",
        "/health",
        validator=lambda obj: (
            obj.get("status") == "healthy"
            and obj.get("services", {}).get("response_mode")
            in ("llm", "knowledge_base"),
            "status=%s" % obj.get("status"),
        ),
    )

    for name, path in (
        ("chat interface page", "/"),
        ("analytics dashboard page", "/analytics"),
    ):
        status, body = call(base, "GET", path)
        passed = status == 200 and "<html" in body.lower()
        results.append((name, passed, status, 200, body[:300], ""))
        print(
            "  %s  %-44s [%s %s]" % ("PASS" if passed else "FAIL", name, status, path)
        )

    check(
        "analytics data endpoint",
        base,
        "GET",
        "/analytics/data",
        validator=has_keys(
            "summary",
            "sentiment_breakdown",
            "language_breakdown",
            "top_queries",
            "daily_trends",
        ),
    )
    check("static manifest served", base, "GET", "/static/manifest.json")
    check("static service worker served", base, "GET", "/static/sw.js")

    print("\n-- Concierge --")
    for label, question in (
        ("rooms", "What types of rooms do you have?"),
        ("dining", "Which restaurants and dining options are available?"),
        ("check-in times", "What time is check-in and check-out?"),
        ("attractions", "What nearby attractions can I visit in Nairobi?"),
    ):
        check(
            "answers %s question" % label,
            base,
            "POST",
            "/chatbot",
            {"question": question},
            validator=non_empty_response,
        )

    check(
        "rejects empty question", base, "POST", "/chatbot", {"question": ""}, expect=400
    )
    check(
        "conversation history", base, "GET", "/history", validator=has_keys("history")
    )
    check("clears conversation history", base, "POST", "/history/clear")

    print("\n-- Rooms and availability --")
    rooms_body = check(
        "lists room types", base, "GET", "/api/rooms", validator=has_keys("rooms")
    )
    room_type = "standard"
    try:
        rooms = json.loads(rooms_body).get("rooms", [])
        if rooms and isinstance(rooms[0], dict):
            room_type = rooms[0].get("type", room_type)
    except Exception:  # noqa: BLE001
        pass

    check(
        "checks availability",
        base,
        "POST",
        "/api/availability",
        {"check_in": CHECK_IN, "check_out": CHECK_OUT, "room_type": room_type},
        validator=has_keys("available"),
    )
    check("rejects missing dates", base, "POST", "/api/availability", {}, expect=400)
    check(
        "lists available rooms",
        base,
        "GET",
        "/api/rooms/available?check_in=%s&check_out=%s" % (CHECK_IN, CHECK_OUT),
        validator=has_keys("rooms"),
    )

    print("\n-- Booking --")
    booking_body = check(
        "creates booking",
        base,
        "POST",
        "/api/bookings",
        {
            "guest_name": "Cavin Otieno",
            "email": "cavin.otieno012@gmail.com",
            "phone": "+254712345678",
            "check_in": CHECK_IN,
            "check_out": CHECK_OUT,
            "room_type": room_type,
        },
        expect=201,
    )

    booking_id = None
    try:
        booking = json.loads(booking_body).get("booking", {})
        booking_id = booking.get("booking_id") or booking.get("id")
    except Exception:  # noqa: BLE001
        pass

    if booking_id:
        check(
            "fetches booking by id",
            base,
            "GET",
            "/api/bookings/%s" % booking_id,
            validator=has_keys("booking"),
        )
        check(
            "cancels booking",
            base,
            "POST",
            "/api/bookings/%s/cancel" % booking_id,
            {"email": "cavin.otieno012@gmail.com"},
            validator=has_keys("success"),
        )

    instant_body = check(
        "creates instant booking with payment",
        base,
        "POST",
        "/api/bookings/instant",
        {
            "guest_name": "Cavin Otieno",
            "email": "cavin.otieno012@gmail.com",
            "phone": "+254712345678",
            "check_in": INSTANT_CHECK_IN,
            "check_out": INSTANT_CHECK_OUT,
            "room_type": room_type,
            "payment_method": "mpesa",
            "payment_details": {"phone": "254712345678"},
        },
        expect=201,
    )

    instant_booking_id = None
    try:
        instant = json.loads(instant_body).get("booking", {})
        instant_booking_id = instant.get("booking_id") or instant.get("id")
    except Exception:  # noqa: BLE001
        pass

    print("\n-- Payments --")
    check(
        "lists payment methods",
        base,
        "GET",
        "/api/payments/methods",
        validator=four_payment_methods,
    )

    transactions = {}
    for method, details in (
        ("mpesa", {"phone": "254712345678"}),
        (
            "credit_card",
            {"number": "4111111111111111", "expiry": "12/28", "cvv": "123"},
        ),
        ("paypal", {}),
        ("bank_transfer", {}),
    ):
        body = check(
            "initiates %s payment" % method,
            base,
            "POST",
            "/api/payments/initiate",
            {
                "booking_id": booking_id or "BK-SMOKE-TEST",
                "amount": 45000,
                "payment_method": method,
                "payment_details": details,
                "customer_info": {
                    "name": "Cavin Otieno",
                    "email": "cavin.otieno012@gmail.com",
                },
            },
        )
        try:
            transactions[method] = json.loads(body).get("transaction_id")
        except Exception:  # noqa: BLE001
            transactions[method] = None

    check(
        "checks mpesa status",
        base,
        "POST",
        "/api/payments/mpesa/status",
        {"checkout_request_id": "SMOKE_TEST_CHECKOUT"},
    )
    check(
        "executes paypal payment",
        base,
        "POST",
        "/api/payments/paypal/execute",
        {"paypal_order_id": "SMOKE-ORDER", "payer_id": "SMOKE-PAYER"},
    )

    if transactions.get("mpesa"):
        check(
            "fetches transaction details",
            base,
            "GET",
            "/api/payments/transaction/%s" % transactions["mpesa"],
        )
    check(
        "fetches booking payment",
        base,
        "GET",
        "/api/payments/booking/%s" % (booking_id or "BK-SMOKE-TEST"),
    )
    check(
        "rejects refund of unknown transaction",
        base,
        "POST",
        "/api/payments/refund",
        {"transaction_id": "TXN-DOES-NOT-EXIST", "reason": "smoke test"},
        expect=400,
    )

    # Release the inventory that this run reserved so repeated runs against the
    # same instance stay repeatable.
    for identifier in (booking_id, instant_booking_id):
        if identifier:
            call(
                base,
                "POST",
                "/api/bookings/%s/cancel" % identifier,
                {"email": "cavin.otieno012@gmail.com"},
            )

    print("\n" + "=" * 76)
    failures = [entry for entry in results if not entry[1]]
    print(
        "SUMMARY: %d passed, %d failed" % (len(results) - len(failures), len(failures))
    )
    print("=" * 76)
    for name, _passed, status, expect, body, detail in failures:
        print("  FAILED: %s (got %s, expected %s) %s" % (name, status, expect, detail))
        print("          %s" % body[:240])

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
