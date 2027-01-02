# Feature Test Report

Automated end-to-end verification of every user facing feature of the
Sarova Hilltop Hotel virtual concierge.

| | |
|---|---|
| Deployment | `https://sarova-hotel-chatbot.cavin-otieno012.workers.dev` |
| Run at | 2027-01-02 19:07:03 UTC |
| Features tested | 65 |
| Passed | 64 |
| Failed | 1 |

Run it again with:

```bash
python scripts/feature_test.py --base-url <deployment-url> \
    --report docs/TESTING.md
```

## Static assets

| Result | Feature | Detail |
|---|---|---|
| Pass | Serves Chat interface | 200, 105990 bytes |
| Pass | Serves Analytics dashboard | 200, 28179 bytes |
| Pass | Serves Progressive web app manifest | 200, 885 bytes |
| Pass | Serves Offline service worker | 200, 1156 bytes |
| Pass | Serves Featured image | 200, 162303 bytes |
| Pass | Serves Hotel knowledge base | 200, 2372 bytes |

## Health

| Result | Feature | Detail |
|---|---|---|
| Pass | Health endpoint reports healthy | status=healthy |
| Pass | Health lists all four payment methods | matched |

## Concierge

| Result | Feature | Detail |
|---|---|---|
| Pass | Answers room question from the right section | matched |
| Pass | Answers dining question from the right section | matched |
| Pass | Answers check-in question from the right section | matched |
| Pass | Answers attraction question from the right section | matched |
| Pass | Answers package question from the right section | matched |
| Pass | Detects English | language=en expected=en |
| Pass | Detects Swahili | language=sw expected=sw |
| Pass | Detects French | language=fr expected=fr |
| Pass | Detects German | language=de expected=de |
| Pass | Detects Spanish | language=es expected=es |
| Pass | Detects negative sentiment | sentiment=negative |
| Pass | Escalation outranks a plain complaint | sentiment=escalate |
| Pass | Detects positive sentiment | sentiment=positive |
| Pass | Triggers an escalation | escalation=True |
| Pass | Rejects an empty question | 400 |
| Pass | Rejects a malformed body | 400 |

## History

| Result | Feature | Detail |
|---|---|---|
| Pass | Returns the conversation history | matched |
| Pass | Clears the conversation history | 200 |

## Rooms

| Result | Feature | Detail |
|---|---|---|
| Pass | Lists the room catalogue | matched |
| Pass | Checks availability for a date range | matched |
| Pass | Rejects missing dates | 400 |
| Pass | Rejects a check-in date in the past | matched |
| Pass | Rejects an invalid date format | matched |
| Pass | Lists available rooms for a range | matched |

## Booking

| Result | Feature | Detail |
|---|---|---|
| Pass | Creates a booking | 201 id=BK20270102190645NJ5Q |
| Pass | Fetches a booking by id | matched |
| Pass | Cancels a booking | matched |
| Pass | Refuses to cancel twice | 400 |
| Pass | Rejects a cancellation with the wrong email | 400 |
| Pass | Rejects a booking with missing fields | 400 |
| **Fail** | Creates an instant booking with a payment | got 400, expected 201 |

## Payments

| Result | Feature | Detail |
|---|---|---|
| Pass | Lists the four payment methods | matched |
| Pass | Rejects an unsupported payment method | 400 |
| Pass | Initiates a mpesa payment | 200 txn=TXN1798916806761QN293M |
| Pass | Initiates a credit_card payment | 200 txn=TXN179891680705525YL23 |
| Pass | Initiates a paypal payment | 200 txn=TXN1798916807347ULCBA3 |
| Pass | Initiates a bank_transfer payment | 200 txn=TXN1798916807629KV4DD6 |
| Pass | Rejects a phone number in the wrong format | 400 |
| Pass | Accepts a local phone number and normalises it | 200 |
| Pass | Takes card details on the provider page, not on ours | 200 |
| Pass | Requires a checkout request id for the M-Pesa status | 400 |
| Pass | Requires a PayPal order and payer for execution | 400 |
| Pass | Reports the M-Pesa status | 200 |
| Pass | Fetches transaction details | matched |
| Pass | Rejects a refund of an unknown transaction | 400 |
| Pass | Refunds a completed payment | matched |
| Pass | Reports the payment for a booking | 200 |
| Pass | Reports the provider and whether it was live | 200 |
| Pass | Rejects an unverified M-Pesa callback | 400 |
| Pass | Rejects an unverified Stripe callback | 400 |
| Pass | Rejects an unverified PayPal callback | 400 |
| Pass | Rejects a bank callback without the shared secret | 400 |
| Pass | Rejects a callback for an unknown provider | 404 |

## Analytics

| Result | Feature | Detail |
|---|---|---|
| Pass | Returns the dashboard metrics | matched |
| Pass | Counts the conversations it served | total_conversations=97 |

## Upload

| Result | Feature | Detail |
|---|---|---|
| Pass | Accepts a booking inquiry file | 200 {"success":true,"filename":"1798916822890_inquiry.pdf","mess |
| Pass | Rejects a disallowed file type | 400 |
