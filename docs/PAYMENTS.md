# Payment Provider Architecture

This document is the contract shared by the Flask application and the Cloudflare
Worker. Both deployments implement the same four payment methods with the same
provider interface, the same environment variables and the same webhook
semantics, so a booking made on one behaves identically on the other.

---

## Design goals

1. **A real provider call whenever credentials are configured.** No simulation is
   used when the environment is complete.
2. **A clearly labelled simulation when credentials are absent**, so a fresh
   clone still demonstrates the whole booking and payment flow.
3. **No raw card data ever reaches our servers.** Card details are entered on a
   provider-hosted page, which keeps the deployment out of PCI-DSS scope.
4. **Every provider call is recorded** on the transaction, together with the
   provider reference that its webhook will report back.

---

## Provider interface

Each provider exposes four operations.

| Operation | Purpose |
|-----------|---------|
| `is_configured()` | True when every credential the provider needs is present |
| `initiate(request)` | Start a payment and return a provider result |
| `verify_webhook(headers, body)` | Confirm a callback really came from the provider |
| `parse_webhook(body)` | Turn a verified callback into a status event |

### Payment request

| Field | Type | Notes |
|-------|------|-------|
| `booking_id` | string | Our booking reference |
| `amount` | number | Amount in Kenyan shillings |
| `currency` | string | `KES` for the booking total |
| `payment_details` | object | Method specific, for example the M-Pesa phone number |
| `customer_info` | object | `name`, `email`, `phone` |
| `return_url` | string | Where the guest returns after an approval flow |
| `cancel_url` | string | Where the guest returns after cancelling |
| `booking_reference` | string | Human readable booking code shown to the guest |

### Provider result

| Field | Type | Notes |
|-------|------|-------|
| `success` | boolean | False when the provider rejected the request |
| `error` | string | Present when `success` is false |
| `message` | string | Sentence shown to the guest |
| `instructions` | object | Ordered steps for the guest |
| `redirect_url` | string | Present when the guest must visit the provider to pay |
| `provider` | string | `mpesa`, `stripe`, `paypal`, `bank_transfer` or `simulation` |
| `live` | boolean | True when a real provider was called |
| `transaction_updates` | object | Fields merged into the transaction record |

### Webhook event

| Field | Type | Notes |
|-------|------|-------|
| `reference` | string | The provider reference we stored on the transaction |
| `status` | string | `completed`, `failed` or `pending` |
| `amount` | number | Amount the provider reported |
| `receipt_number` | string | Provider receipt or confirmation number |
| `raw` | object | The unmodified callback payload |

---

## Method one: M-Pesa, Safaricom Daraja STK Push

The guest receives a prompt on their phone and confirms with their PIN. No
redirect is needed.

| Variable | Required | Purpose |
|----------|----------|---------|
| `MPESA_CONSUMER_KEY` | yes | Daraja consumer key |
| `MPESA_CONSUMER_SECRET` | yes | Daraja consumer secret |
| `MPESA_SHORTCODE` | yes | Paybill or Till number |
| `MPESA_PASSKEY` | yes | Passkey issued in the Daraja portal |
| `MPESA_CALLBACK_URL` | yes | Public URL of our M-Pesa webhook |
| `MPESA_ENVIRONMENT` | no | `sandbox` (default) or `live` |
| `MPESA_TRANSACTION_TYPE` | no | `CustomerPayBillOnline` (default) |
| `MPESA_PARTY_B` | no | Defaults to the shortcode |

**Flow**

1. `GET {base}/oauth/v1/generate?grant_type=client_credentials` with HTTP Basic
   authentication built from the consumer key and secret. The response carries
   `access_token` and `expires_in`.
2. `POST {base}/mpesa/stkpush/v1/processrequest` with the bearer token and a
   body of `BusinessShortCode`, `Password`, `Timestamp`, `TransactionType`,
   `Amount`, `PartyA`, `PartyB`, `PhoneNumber` and `CallBackURL`.
   `Password` is the base64 of shortcode, passkey and timestamp. `Timestamp`
   is `YYYYMMDDHHmmss` in Africa/Nairobi time.
3. The response carries `CheckoutRequestID`, which is stored on the
   transaction as the provider reference.
4. Safaricom posts the result to the callback URL. `ResultCode` of `0` means
   the guest completed the payment.

**Base URLs**: `https://sandbox.safaricom.co.ke` for sandbox and
`https://api.safariscom.co.ke` for live.

**Callback**: `POST /api/payments/webhook/mpesa`. The body carries
`ResultCode`, `CheckoutRequestID`, `Amount`, `ReceiptNumber` and
`TransactionDate`. The callback is accepted when the body reports a known
checkout request id for our shortcode.

---

## Method two: Card, Stripe Checkout

The guest is sent to a Stripe hosted page, so card details never touch our
servers.

| Variable | Required | Purpose |
|----------|----------|---------|
| `STRIPE_API_KEY` | yes | Stripe secret key, `sk_...` |
| `STRIPE_WEBHOOK_SECRET` | yes | Signing secret, `whsec_...` |
| `STRIPE_PUBLISHABLE_KEY` | no | Only needed if the client renders Stripe elements |
| `STRIPE_CURRENCY` | no | `usd` (default) |

**Flow**

1. `POST https://api.stripe.com/v1/checkout/sessions` with the secret key as a
   bearer token and a form encoded body of `mode=payment`, `success_url`,
   `cancel_url`, `customer_email`, `client_reference_id`,
   `metadata[booking_id]` and one `line_items` entry holding the currency, the
   unit amount and the product name.
2. The response carries `id` and `url`. The session id is the provider
   reference and `url` is returned as `redirect_url`.
3. Stripe posts `checkout.session.completed` to the webhook. The session is
   identified by `data.object.client_reference_id`, which holds the booking id,
   or by the stored session id.

**Callback**: `POST /api/payments/webhook/stripe`. The `Stripe-Signature`
header carries `t=<timestamp>,v1=<signature>`. The signature is the
HMAC-SHA256 of `<timestamp>.<raw body>` keyed with the webhook secret. The
timestamp must be within five minutes of the current time and the comparison
must be constant time.

---

## Method three: PayPal Orders

The guest approves the payment on PayPal and returns to the application.

| Variable | Required | Purpose |
|----------|----------|---------|
| `PAYPAL_CLIENT_ID` | yes | PayPal REST application client id |
| `PAYPAL_CLIENT_SECRET` | yes | PayPal REST application secret |
| `PAYPAL_MODE` | no | `sandbox` (default) or `live` |
| `PAYPAL_CURRENCY` | no | `USD` (default) |

**Flow**

1. `POST {base}/v1/oauth2/token` with HTTP Basic authentication and
   `grant_type=client_credentials`, which returns an `access_token`.
2. `POST {base}/v2/checkout/orders` with the bearer token and a body of
   `intent=CAPTURE`, a single `purchase_units` entry with the amount, and
   `application_context` holding `brand_name`, `return_url` and `cancel_url`.
3. The response carries `id`, which is the provider reference, and a `links`
   entry with `rel` of `approve`. That link is returned as `redirect_url`.
4. After the guest approves, the order is captured with
   `POST {base}/v2/checkout/orders/{id}/capture`.

**Base URLs**: `https://api-m.sandbox.paypal.com` for sandbox and
`https://api-m.paypal.com` for live.

**Callback**: `POST /api/payments/webhook/paypal`. The signature is confirmed
with `POST {base}/v1/notifications/verify-webhook-signature`, which receives
`auth_algo`, `cert_url`, `transmission_id`, `transmission_sig`, `webhook_id`
and `webhook_event`.

---

## Method four: Bank transfer

A transfer is confirmed by the reservations team or by a reconciliation
callback. No external API is involved.

| Variable | Required | Purpose |
|----------|----------|---------|
| `BANK_NAME` | yes | Bank name shown to the guest |
| `BANK_ACCOUNT_NAME` | yes | Account name shown to the guest |
| `BANK_ACCOUNT_NUMBER` | yes | Account number shown to the guest |
| `BANK_SWIFT_CODE` | no | Swift or BIC code |
| `BANK_WEBHOOK_SECRET` | no | Shared secret for reconciliation callbacks |

**Flow**

1. A unique reference is generated and stored as the provider reference. The
   guest receives the bank details and the reference to quote.
2. The reservations team confirms the transfer, or a reconciliation service
   posts to the webhook.

**Callback**: `POST /api/payments/webhook/bank`. The request must carry the
shared secret in the `X-Webhook-Secret` header and a body with `reference`,
`status` and an optional `receipt_number`.

---

## Currency

Bookings are priced in Kenyan shillings. M-Pesa charges in KES. Stripe and
PayPal charge in their own currencies, so the amount is converted at the
provider boundary.

| Variable | Default | Purpose |
|----------|---------|---------|
| `PAYMENT_FX_RATE_KES_TO_USD` | `0.0077` | Shillings to dollars |

The conversion is applied only to Stripe and PayPal, and the rate is always
recorded on the transaction.

---

## Transaction state

| Status | Meaning |
|--------|---------|
| `pending` | Created, no provider response yet |
| `processing` | The provider accepted the request and is waiting for the guest |
| `completed` | The guest paid |
| `failed` | The provider or the guest rejected the payment |
| `refunded` | A completed payment was reversed |

A webhook moves a transaction to `completed` or `failed`. Only a completed
payment marks the booking as paid.

---

## Webhook endpoints

| Path | Provider |
|------|----------|
| `/api/payments/webhook/mpesa` | Safaricom Daraja |
| `/api/payments/webhook/stripe` | Stripe |
| `/api/payments/webhook/paypal` | PayPal |
| `/api/payments/webhook/bank` | Bank reconciliation |

Every webhook answers with a small JSON body and never leaks provider secrets.
