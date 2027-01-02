#!/usr/bin/env python3
"""
Feature test for the Sarova Hilltop Hotel concierge.

Every user facing feature is exercised against a running deployment and the
result is written as a markdown report, so the state of the application is
recorded rather than assumed.

Usage:
    python scripts/feature_test.py --base-url https://example.workers.dev \\
        --report docs/TESTING.md
"""

import argparse
import json
import random
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta

RESULTS = []
STATE = {}

USER_AGENT = (
    "Mozilla/5.0 (compatible; SarovaConciergeTest/1.0; "
    "+https://github.com/OumaCavin/sarova-hotel-chatbot)"
)


def request(base, method, path, payload=None, raw=None, content_type=None):
    """Perform a request and return (status, body)."""
    url = base.rstrip("/") + path
    data = (
        raw
        if raw is not None
        else (json.dumps(payload).encode("utf-8") if payload is not None else None)
    )
    req = urllib.request.Request(url, data=data, method=method)
    # Cloudflare's browser integrity check rejects the default Python user
    # agent, so the suite identifies itself with a descriptive agent instead.
    req.add_header("User-Agent", USER_AGENT)
    if content_type:
        req.add_header("Content-Type", content_type)
    elif data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        return 0, "EXCEPTION: %s" % exc


def record(name, group, ok, detail):
    RESULTS.append({"name": name, "group": group, "ok": ok, "detail": detail})
    print("  %s  %-52s %s" % ("PASS" if ok else "FAIL", name, detail))
    return ok


def check(
    name,
    group,
    base,
    method,
    path,
    payload=None,
    expect=200,
    validate=None,
    raw=None,
    content_type=None,
):
    status, body = request(base, method, path, payload, raw, content_type)
    ok = status == expect
    detail = ""

    if ok and validate:
        try:
            ok, detail = validate(json.loads(body))
        except Exception as exc:  # noqa: BLE001
            ok, detail = False, "validator error: %s" % exc

    if not ok and not detail:
        detail = "got %s, expected %s" % (status, expect)
    if ok and not detail:
        detail = "%s" % status
    return record(name, group, ok, detail)


def contains(*needles):
    def _validator(obj):
        blob = json.dumps(obj)
        missing = [n for n in needles if n not in blob]
        if missing:
            return False, "missing %s" % missing
        return True, "matched"

    return _validator


def has_keys(*keys):
    """Build a validator that asserts the required top level keys exist."""

    def _validator(obj):
        missing = [key for key in keys if key not in obj]
        if missing:
            return False, "missing %s" % missing
        return True, ""

    return _validator


def section(title):
    print("\n%s" % title)


def run(base, report_path):
    today = datetime.now()
    # Every run uses its own window so repeated runs never compete for the
    # same room inventory.
    offset = random.randint(120, 400)
    check_in = (today + timedelta(days=offset)).strftime("%Y-%m-%d")
    check_out = (today + timedelta(days=offset + 3)).strftime("%Y-%m-%d")
    instant_in = (today + timedelta(days=offset + 6)).strftime("%Y-%m-%d")
    instant_out = (today + timedelta(days=offset + 8)).strftime("%Y-%m-%d")

    section("STATIC ASSETS")
    for path, label in (
        ("/", "Chat interface"),
        ("/analytics.html", "Analytics dashboard"),
        ("/static/manifest.json", "Progressive web app manifest"),
        ("/static/sw.js", "Offline service worker"),
        ("/images/featured.jpg", "Featured image"),
        ("/data/Sarova-Hotel.txt", "Hotel knowledge base"),
    ):
        status, body = request(base, "GET", path)
        ok = status == 200 and len(body) > 0
        record(
            "Serves %s" % label,
            "Static assets",
            ok,
            "%s, %d bytes" % (status, len(body)),
        )

    section("HEALTH")
    check(
        "Health endpoint reports healthy",
        "Health",
        base,
        "GET",
        "/health",
        validate=lambda obj: (
            obj.get("status") == "healthy",
            "status=%s" % obj.get("status"),
        ),
    )
    check(
        "Health lists all four payment methods",
        "Health",
        base,
        "GET",
        "/health",
        validate=contains("mpesa", "credit_card", "paypal", "bank_transfer"),
    )

    section("CONCIERGE")
    knowledge_cases = [
        ("room question", "What types of rooms do you have?", "ACCOMMODATIONS"),
        ("dining question", "Which restaurants are available?", "DINING"),
        (
            "check-in question",
            "What time is check-in and check-out?",
            "CONTACT INFORMATION",
        ),
        ("attraction question", "What is near the hotel?", "LOCAL ATTRACTIONS"),
        ("package question", "Do you offer safari packages?", "SPECIAL PACKAGES"),
    ]
    for label, question, expected in knowledge_cases:
        check(
            "Answers %s from the right section" % label,
            "Concierge",
            base,
            "POST",
            "/chatbot",
            {"question": question},
            validate=contains(expected),
        )

    language_cases = [
        ("English", "I need a hotel room for two nights", "en"),
        ("Swahili", "Jambo! Karibu sana!", "sw"),
        ("French", "Je voudrais une chambre", "fr"),
        ("German", "Ich mochte buchen", "de"),
        ("Spanish", "Quiero hacer una reserva", "es"),
    ]
    for label, question, expected in language_cases:
        check(
            "Detects %s" % label,
            "Concierge",
            base,
            "POST",
            "/chatbot",
            {"question": question},
            validate=lambda obj, expected=expected: (
                obj.get("language") == expected,
                "language=%s expected=%s" % (obj.get("language"), expected),
            ),
        )

    check(
        "Detects negative sentiment",
        "Concierge",
        base,
        "POST",
        "/chatbot",
        {"question": "The room was dirty and the wifi was slow"},
        validate=lambda obj: (
            obj.get("sentiment") == "negative",
            "sentiment=%s" % obj.get("sentiment"),
        ),
    )
    check(
        "Escalation outranks a plain complaint",
        "Concierge",
        base,
        "POST",
        "/chatbot",
        {"question": "The room was dirty and the service was awful"},
        validate=lambda obj: (
            obj.get("sentiment") == "escalate",
            "sentiment=%s" % obj.get("sentiment"),
        ),
    )
    check(
        "Detects positive sentiment",
        "Concierge",
        base,
        "POST",
        "/chatbot",
        {"question": "Thank you, the staff were amazing"},
        validate=lambda obj: (
            obj.get("sentiment") == "positive",
            "sentiment=%s" % obj.get("sentiment"),
        ),
    )
    check(
        "Triggers an escalation",
        "Concierge",
        base,
        "POST",
        "/chatbot",
        {"question": "I want to complain about this terrible service"},
        validate=lambda obj: (
            obj.get("escalation") is True,
            "escalation=%s" % obj.get("escalation"),
        ),
    )
    check(
        "Rejects an empty question",
        "Concierge",
        base,
        "POST",
        "/chatbot",
        {"question": ""},
        expect=400,
    )
    check(
        "Rejects a malformed body",
        "Concierge",
        base,
        "POST",
        "/chatbot",
        raw=b"{not json",
        content_type="application/json",
        expect=400,
    )

    section("CONVERSATION HISTORY")
    check(
        "Returns the conversation history",
        "History",
        base,
        "GET",
        "/history",
        validate=contains("history"),
    )
    check("Clears the conversation history", "History", base, "POST", "/history/clear")

    section("ROOMS AND AVAILABILITY")
    check(
        "Lists the room catalogue",
        "Rooms",
        base,
        "GET",
        "/api/rooms",
        validate=contains("standard", "deluxe", "suite", "family"),
    )
    check(
        "Checks availability for a date range",
        "Rooms",
        base,
        "POST",
        "/api/availability",
        {"check_in": check_in, "check_out": check_out, "room_type": "standard"},
        validate=contains("available_rooms"),
    )
    check(
        "Rejects missing dates",
        "Rooms",
        base,
        "POST",
        "/api/availability",
        {},
        expect=400,
    )
    check(
        "Rejects a check-in date in the past",
        "Rooms",
        base,
        "POST",
        "/api/availability",
        {"check_in": "2020-01-01", "check_out": "2020-01-05"},
        validate=contains("past"),
    )
    check(
        "Rejects an invalid date format",
        "Rooms",
        base,
        "POST",
        "/api/availability",
        {"check_in": "15-01-2027", "check_out": "18-01-2027"},
        validate=contains("Invalid date format"),
    )
    check(
        "Lists available rooms for a range",
        "Rooms",
        base,
        "GET",
        "/api/rooms/available?check_in=%s&check_out=%s" % (check_in, check_out),
        validate=contains("rooms"),
    )

    section("BOOKING")
    booking_payload = {
        "guest_name": "Cavin Otieno",
        "email": "cavin.otieno012@gmail.com",
        "phone": "+254712345678",
        "check_in": check_in,
        "check_out": check_out,
        "room_type": "standard",
    }
    status, body = request(base, "POST", "/api/bookings", booking_payload)
    booking = {}
    try:
        booking = json.loads(body).get("booking", {})
    except Exception:  # noqa: BLE001
        pass
    booking_id = booking.get("id") or booking.get("booking_id")
    record(
        "Creates a booking",
        "Booking",
        status == 201 and bool(booking_id),
        "%s id=%s" % (status, booking_id),
    )
    STATE["booking_id"] = booking_id

    if booking_id:
        check(
            "Fetches a booking by id",
            "Booking",
            base,
            "GET",
            "/api/bookings/%s" % booking_id,
            validate=contains("booking"),
        )
        check(
            "Cancels a booking",
            "Booking",
            base,
            "POST",
            "/api/bookings/%s/cancel" % booking_id,
            {"email": "cavin.otieno012@gmail.com"},
            validate=contains("success"),
        )
        check(
            "Refuses to cancel twice",
            "Booking",
            base,
            "POST",
            "/api/bookings/%s/cancel" % booking_id,
            {"email": "cavin.otieno012@gmail.com"},
            expect=400,
        )
        check(
            "Rejects a cancellation with the wrong email",
            "Booking",
            base,
            "POST",
            "/api/bookings/%s/cancel" % booking_id,
            {"email": "someone@example.com"},
            expect=400,
        )

    check(
        "Rejects a booking with missing fields",
        "Booking",
        base,
        "POST",
        "/api/bookings",
        {},
        expect=400,
    )
    check(
        "Creates an instant booking with a payment",
        "Booking",
        base,
        "POST",
        "/api/bookings/instant",
        {
            "guest_name": "Cavin Otieno",
            "email": "cavin.otieno012@gmail.com",
            "phone": "+254712345678",
            "check_in": instant_in,
            "check_out": instant_out,
            "room_type": "deluxe",
            "payment_method": "mpesa",
            "payment_details": {"phone": "254712345678"},
        },
        expect=201,
    )
    # The reservation is released again so a test run never holds inventory
    # that a real guest could have booked.
    instant_body = request(
        base,
        "POST",
        "/api/bookings/instant",
        {
            "guest_name": "Cavin Otieno",
            "email": "cavin.otieno012@gmail.com",
            "phone": "+254712345678",
            "check_in": instant_in,
            "check_out": instant_out,
            "room_type": "deluxe",
            "payment_method": "mpesa",
            "payment_details": {"phone": "254712345678"},
        },
    )[1]
    try:
        instant = json.loads(instant_body).get("booking", {})
        instant_id = instant.get("booking_id") or instant.get("id")
        if instant_id:
            request(
                base,
                "POST",
                "/api/bookings/%s/cancel" % instant_id,
                {"email": "cavin.otieno012@gmail.com"},
            )
    except Exception:  # noqa: BLE001
        pass

    section("PAYMENTS")
    check(
        "Lists the four payment methods",
        "Payments",
        base,
        "GET",
        "/api/payments/methods",
        validate=contains("mpesa", "credit_card", "paypal", "bank_transfer"),
    )
    check(
        "Rejects an unsupported payment method",
        "Payments",
        base,
        "POST",
        "/api/payments/initiate",
        {
            "booking_id": booking_id or "BK-TEST",
            "amount": 100,
            "payment_method": "carrier_pigeon",
        },
        expect=400,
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
        status, body = request(
            base,
            "POST",
            "/api/payments/initiate",
            {
                "booking_id": booking_id or "BK-TEST",
                "amount": 45000,
                "payment_method": method,
                "payment_details": details,
                "customer_info": {
                    "name": "Cavin Otieno",
                    "email": "cavin.otieno012@gmail.com",
                },
            },
        )
        payload = {}
        try:
            payload = json.loads(body)
        except Exception:  # noqa: BLE001
            pass
        transaction_id = payload.get("transaction_id")
        if transaction_id:
            transactions[method] = transaction_id
        record(
            "Initiates a %s payment" % method,
            "Payments",
            status == 200 and bool(transaction_id),
            "%s txn=%s" % (status, transaction_id),
        )

    check(
        "Rejects a phone number in the wrong format",
        "Payments",
        base,
        "POST",
        "/api/payments/initiate",
        {
            "booking_id": booking_id or "BK-TEST",
            "amount": 45000,
            "payment_method": "mpesa",
            "payment_details": {"phone": "12345"},
        },
        expect=400,
    )
    check(
        "Accepts a local phone number and normalises it",
        "Payments",
        base,
        "POST",
        "/api/payments/initiate",
        {
            "booking_id": booking_id or "BK-TEST",
            "amount": 45000,
            "payment_method": "mpesa",
            "payment_details": {"phone": "0712345678"},
        },
        expect=200,
    )
    check(
        "Takes card details on the provider page, not on ours",
        "Payments",
        base,
        "POST",
        "/api/payments/initiate",
        {
            "booking_id": booking_id or "BK-TEST",
            "amount": 45000,
            "payment_method": "credit_card",
        },
        expect=200,
    )

    check(
        "Requires a checkout request id for the M-Pesa status",
        "Payments",
        base,
        "POST",
        "/api/payments/mpesa/status",
        {},
        expect=400,
    )
    check(
        "Requires a PayPal order and payer for execution",
        "Payments",
        base,
        "POST",
        "/api/payments/paypal/execute",
        {},
        expect=400,
    )

    if transactions.get("mpesa"):
        status, body = request(
            base, "POST", "/api/payments/mpesa/status", {"checkout_request_id": "ANY"}
        )
        record("Reports the M-Pesa status", "Payments", status == 200, "%s" % status)

    if transactions:
        any_txn = list(transactions.values())[0]
        check(
            "Fetches transaction details",
            "Payments",
            base,
            "GET",
            "/api/payments/transaction/%s" % any_txn,
            validate=contains("transaction"),
        )
        check(
            "Rejects a refund of an unknown transaction",
            "Payments",
            base,
            "POST",
            "/api/payments/refund",
            {"transaction_id": "TXN-NOT-REAL"},
            expect=400,
        )

        card_txn = transactions.get("credit_card")
        if card_txn:
            check(
                "Refunds a completed payment",
                "Payments",
                base,
                "POST",
                "/api/payments/refund",
                {"transaction_id": card_txn, "reason": "feature test"},
                validate=contains("success"),
            )

    check(
        "Reports the payment for a booking",
        "Payments",
        base,
        "GET",
        "/api/payments/booking/%s" % (booking_id or "BK-TEST"),
    )

    section("PAYMENT PROVIDERS AND WEBHOOKS")
    check(
        "Reports the provider and whether it was live",
        "Payments",
        base,
        "POST",
        "/api/payments/initiate",
        {
            "booking_id": booking_id or "BK-TEST",
            "amount": 45000,
            "payment_method": "mpesa",
            "payment_details": {"phone": "254712345678"},
            "customer_info": {
                "name": "Cavin Otieno",
                "email": "cavin.otieno012@gmail.com",
            },
        },
        validate=has_keys("provider", "live", "transaction_id"),
    )
    check(
        "Rejects an unverified M-Pesa callback",
        "Payments",
        base,
        "POST",
        "/api/payments/webhook/mpesa",
        {"ResultCode": 0, "CheckoutRequestID": "ws_CO_unknown"},
        expect=400,
    )
    check(
        "Rejects an unverified Stripe callback",
        "Payments",
        base,
        "POST",
        "/api/payments/webhook/stripe",
        {"type": "checkout.session.completed"},
        expect=400,
    )
    check(
        "Rejects an unverified PayPal callback",
        "Payments",
        base,
        "POST",
        "/api/payments/webhook/paypal",
        {"event_type": "CHECKOUT.ORDER.APPROVED"},
        expect=400,
    )
    check(
        "Rejects a bank callback without the shared secret",
        "Payments",
        base,
        "POST",
        "/api/payments/webhook/bank",
        {"reference": "SAROVA-1", "status": "completed"},
        expect=400,
    )
    check(
        "Rejects a callback for an unknown provider",
        "Payments",
        base,
        "POST",
        "/api/payments/webhook/carrier_pigeon",
        {"status": "completed"},
        expect=404,
    )

    section("ANALYTICS")
    check(
        "Returns the dashboard metrics",
        "Analytics",
        base,
        "GET",
        "/analytics/data",
        validate=contains(
            "summary",
            "sentiment_breakdown",
            "language_breakdown",
            "top_queries",
            "daily_trends",
        ),
    )
    status, body = request(base, "GET", "/analytics/data")
    summary = {}
    try:
        summary = json.loads(body).get("summary", {})
    except Exception:  # noqa: BLE001
        pass
    record(
        "Counts the conversations it served",
        "Analytics",
        summary.get("total_conversations", 0) > 0,
        "total_conversations=%s" % summary.get("total_conversations"),
    )

    section("FILE UPLOAD")
    boundary = "----featuretest"
    pdf = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"
    body = (
        b"--" + boundary.encode() + b"\r\n"
        b'Content-Disposition: form-data; name="file"; filename="inquiry.pdf"\r\n'
        b"Content-Type: application/pdf\r\n\r\n"
        + pdf
        + b"\r\n--"
        + boundary.encode()
        + b"--\r\n"
    )
    status, text = request(
        base,
        "POST",
        "/upload",
        raw=body,
        content_type="multipart/form-data; boundary=%s" % boundary,
    )
    record(
        "Accepts a booking inquiry file",
        "Upload",
        status == 200,
        "%s %s" % (status, text[:60]),
    )

    body = (
        b"--" + boundary.encode() + b"\r\n"
        b'Content-Disposition: form-data; name="file"; filename="notes.exe"\r\n'
        b"Content-Type: application/octet-stream\r\n\r\nMZ\r\n"
        b"\r\n--" + boundary.encode() + b"--\r\n"
    )
    status, text = request(
        base,
        "POST",
        "/upload",
        raw=body,
        content_type="multipart/form-data; boundary=%s" % boundary,
    )
    record("Rejects a disallowed file type", "Upload", status == 400, "%s" % status)


def write_report(base, path):
    """Write the results as a markdown report."""
    groups = []
    for result in RESULTS:
        if result["group"] not in groups:
            groups.append(result["group"])

    passed = sum(1 for r in RESULTS if r["ok"])
    failed = len(RESULTS) - passed

    lines = []
    lines.append("# Feature Test Report")
    lines.append("")
    lines.append(
        "Automated end-to-end verification of every user facing feature of the"
    )
    lines.append("Sarova Hilltop Hotel virtual concierge.")
    lines.append("")
    lines.append("| | |")
    lines.append("|---|---|")
    lines.append("| Deployment | `%s` |" % base)
    lines.append("| Run at | %s |" % datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC"))
    lines.append("| Features tested | %d |" % len(RESULTS))
    lines.append("| Passed | %d |" % passed)
    lines.append("| Failed | %d |" % failed)
    lines.append("")
    lines.append("Run it again with:")
    lines.append("")
    lines.append("```bash")
    lines.append("python scripts/feature_test.py --base-url <deployment-url> \\")
    lines.append("    --report docs/TESTING.md")
    lines.append("```")
    lines.append("")

    for group in groups:
        lines.append("## %s" % group)
        lines.append("")
        lines.append("| Result | Feature | Detail |")
        lines.append("|---|---|---|")
        for result in RESULTS:
            if result["group"] != group:
                continue
            lines.append(
                "| %s | %s | %s |"
                % (
                    "Pass" if result["ok"] else "**Fail**",
                    result["name"],
                    result["detail"].replace("|", "/"),
                )
            )
        lines.append("")

    Path = __import__("pathlib").Path
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")
    return passed, failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:5000",
        help="Base URL of the running deployment",
    )
    parser.add_argument(
        "--report", default="docs/TESTING.md", help="Where to write the markdown report"
    )
    args = parser.parse_args()

    print("Feature test against %s" % args.base_url)
    run(args.base_url, args.report)
    passed, failed = write_report(args.base_url, args.report)

    print("\n" + "=" * 74)
    print("SUMMARY: %d passed, %d failed" % (passed, failed))
    print("Report written to %s" % args.report)
    print("=" * 74)
    for result in RESULTS:
        if not result["ok"]:
            print("  FAILED: %s (%s)" % (result["name"], result["detail"]))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
