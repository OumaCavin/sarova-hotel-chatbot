# Payment Setup Guide

This is the ordered, end to end guide for turning on real payments. Follow it
in sequence and each step depends on the one before it.

| You need | Where it goes |
|----------|---------------|
| A Cloudflare account | Owns the deployment |
| A Safaricom Daraja app | M-Pesa |
| A Stripe account | Card payments |
| A PayPal developer account | PayPal payments |
| Your bank details | Bank transfer |

The credential names, the variables they map to and the dashboards they come
from are listed in [SECRETS.md](SECRETS.md). The provider design is in
[PAYMENTS.md](PAYMENTS.md).

---

## Step 1 - Cloudflare account and API token

1. Sign in at https://dash.cloudflare.com
2. Open **My Profile, API Tokens** and create a token. The **Edit Cloudflare
   Workers** template already carries the right permissions.
3. Confirm the token can create namespaces and read the account:

   | Permission | Access | Why |
   |------------|--------|-----|
   | Workers Scripts | Edit | Uploads the Worker |
   | Workers KV Storage | Edit | Creates and writes the booking namespace |
   | Workers Tail | Read | Reads the Worker log while you test |

4. Copy the **Account ID** from the Cloudflare dashboard, **Workers and Pages,
   Overview**.

5. Add both as repository secrets under **Settings, Secrets and variables,
   Actions, New repository secret**:

   ```
   CLOUDFLARE_API_TOKEN
   CLOUDFLARE_ACCOUNT_ID
   ```

   These two are the only secrets the repository needs. The payment
   credentials never go here.

## Step 2 - Deploy once so the Worker has a URL

Push to `main`. The **Deploy to Cloudflare Workers** workflow provisions the KV
namespace and publishes the Worker.

Your Worker is named `sarova-hotel-chatbot`, so its address is:

```
https://sarova-hotel-chatbot.<your-account-subdomain>.workers.dev
```

The account subdomain is the one shown on the Cloudflare dashboard. For this
repository it is `cavin-otieno012`, so the address is:

```
https://sarova-hotel-chatbot.cavin-otieno012.workers.dev
```

You need that address before you can register a webhook.

## Step 3 - Safaricom Daraja for M-Pesa

1. Sign in at https://developer.safaricom.co.ke and create an app.
2. Open **App, Credentials** and note the consumer key, the consumer secret,
   the business shortcode and the passkey.
3. Stay in **sandbox** while you test. The sandbox only delivers the prompt to
   the test MSISDN published in the portal, usually `254708374149` or
   `254708375150`. A real phone number receives nothing in sandbox.
4. The callback URL is set per request and should also be saved in the portal
   under **App, Callback URL**:

   ```
   https://sarova-hotel-chatbot.cavin-otieno012.workers.dev/api/payments/webhook/mpesa
   ```

5. The guest phone number must be in the form `2547XXXXXXXX`. A local number
   such as `0712345678` is accepted and converted.

## Step 4 - Stripe for card payments

1. Sign in at https://dashboard.stripe.com and switch on **Test mode** while
   you develop.
2. Open **Developers, API keys** and copy the **Secret key**.
3. Open **Developers, Webhooks, Add endpoint** and register:

   ```
   https://sarova-hotel-chatbot.cavin-otieno012.workers.dev/api/payments/webhook/stripe
   ```

4. Select the event `checkout.session.completed`.
5. Copy the **Signing secret** of the new endpoint. That value is the webhook
   secret, and it differs from the secret key.

Card details are entered on the Stripe hosted page, so no card data ever
reaches this application and the deployment stays outside PCI-DSS scope.

## Step 5 - PayPal

1. Sign in at https://developer.paypal.com/dashboard and open **My Apps, App,
   Credentials** to copy the client id and the client secret.
2. Open **My Apps, App, Webhooks, Add webhook** and register:

   ```
   https://sarova-hotel-chatbot.cavin-otieno012.workers.dev/api/payments/webhook/paypal
   ```

3. Select the events `CHECKOUT.ORDER.APPROVED` and `PAYMENT.CAPTURE.COMPLETED`.

The PayPal webhook is confirmed against PayPal itself, so it needs working
credentials to be accepted.

## Step 6 - Bank transfer

1. Add your bank name, the account name and the account number.
2. Choose a long random value for the reconciliation secret and share it only
   with the service that confirms transfers.
3. The reconciliation service posts to:

   ```
   https://sarova-hotel-chatbot.cavin-otieno012.workers.dev/api/payments/webhook/bank
   ```

   with the header `X-Webhook-Secret` and a body of `reference`, `status` and an
   optional `receipt_number`.

## Step 7 - Twilio for WhatsApp and SMS notifications (optional)

The booking confirmation is sent through Twilio when it is configured. The
booking itself works without it, it just does not send a message.

1. Sign in at https://console.twilio.com and create an account.
2. Open **Phone Numbers** and buy a number that can send SMS. The number is
   written with the country code, for example `+254...`.
3. For WhatsApp, either use a dedicated WhatsApp sender or join the sandbox
   from the number you send from.
4. Copy the **Account SID** and the **Auth Token** from the console.
5. Set the senders:

   | Variable | Value |
   |----------|-------|
   | `TWILIO_ACCOUNT_SID` | The account identifier |
   | `TWILIO_AUTH_TOKEN` | The account token |
   | `TWILIO_WHATSAPP_FROM` | The WhatsApp sender, for example `whatsapp:+14155238886` |
   | `TWILIO_SMS_FROM` | The SMS sender, for example `+254...` |

The hotel contact number that guests see is set separately with
`HOTEL_PHONE`, which defaults to `+254 708 101 604`.

## Step 8 - Put the credentials in the runtime

For the Cloudflare Workers deployment:

```bash
cd worker
npx wrangler secret put MPESA_CONSUMER_KEY
npx wrangler secret put MPESA_CONSUMER_SECRET
npx wrangler secret put MPESA_SHORTCODE
npx wrangler secret put MPESA_PASSKEY
npx wrangler secret put MPESA_CALLBACK_URL
npx wrangler secret put STRIPE_API_KEY
npx wrangler secret put STRIPE_WEBHOOK_SECRET
npx wrangler secret put PAYPAL_CLIENT_ID
npx wrangler secret put PAYPAL_CLIENT_SECRET
npx wrangler secret put BANK_NAME
npx wrangler secret put BANK_ACCOUNT_NAME
npx wrangler secret put BANK_ACCOUNT_NUMBER
```

Each value is encrypted before it leaves your machine. Confirm what is set
without revealing anything:

```bash
npx wrangler secret list
```

The secret change is published by the next deployment. Push a commit, or run
the workflow from the Actions tab.

For the Flask deployments set the same variable names in the environment of
your Render service, Railway project or Fly.io application.

## Step 9 - Verify a payment end to end

Start the payment:

```bash
curl -X POST https://sarova-hotel-chatbot.cavin-otieno012.workers.dev/api/payments/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "booking_id": "BK-CHECK-1",
    "amount": 100,
    "payment_method": "mpesa",
    "payment_details": { "phone": "254708374149" },
    "customer_info": {
      "name": "Cavin Otieno",
      "email": "cavin.otieno012@gmail.com"
    }
  }'
```

The response carries `"live": true` once the credentials are in place, and
`"live": false` while the method is still simulated.

Read the transaction back:

```bash
curl https://sarova-hotel-chatbot.cavin-otieno012.workers.dev/api/payments/transaction/<transaction_id>
```

The status moves from `processing` to `completed` when the provider callback
arrives. For M-Pesa the guest confirms on their phone, the Daraja callback
posts to the webhook and the transaction is marked as paid. The reservation is
then marked as paid as well.

Watch the Worker log while you test:

```bash
cd worker
npx wrangler tail --format pretty
```

## Step 10 - Move from sandbox to live

| Provider | Sandbox | Live |
|----------|---------|------|
| M-Pesa | `MPESA_ENVIRONMENT=sandbox` with the sandbox shortcode and passkey | `MPESA_ENVIRONMENT=live` with the live shortcode and passkey from the Daraja portal |
| Card | A Stripe **test** secret key | A Stripe **live** secret key |
| PayPal | `PAYPAL_MODE=sandbox` | `PAYPAL_MODE=live` |
| Bank | Your test details | Your real details |

The webhook URLs stay the same as long as the Worker address does not change.
Take the credentials from the live dashboards rather than reusing the sandbox
ones, and never test a live payment with a sandbox credential.

## Step 11 - When something does not arrive

**The guest never sees the M-Pesa prompt.**
Check the phone number is the Daraja sandbox test MSISDN, that the shortcode
and passkey are the sandbox ones and that `MPESA_CALLBACK_URL` is reachable
from the internet.

**The transaction stays on `processing`.**
The callback did not arrive or it was refused. Read the Worker log with
`npx wrangler tail`. A callback that arrives for a transaction that does not
exist is refused with `400`, and a Stripe callback with the wrong signature is
refused the same way.

**The Stripe webhook is refused.**
The signing secret must be the one belonging to the endpoint that is actually
being called. A Stripe endpoint has its own signing secret, and the timestamp
must be within five minutes, so check the clock on the runner if you deploy
from a machine with a skewed time.

**The PayPal webhook is refused.**
PayPal confirms the signature itself, so it needs working client credentials
and a reachable endpoint.

**The Worker secret was set but nothing changed.**
A secret is published by a deployment. Push a commit or run the deployment
workflow again.

---

## Checklist

| Task | Done |
|------|------|
| Cloudflare API token created with Workers Scripts, Workers KV and Workers Tail | |
| Cloudflare account id copied | |
| Both added as repository secrets | |
| Worker deployed, address known | |
| Daraja app created, sandbox credentials copied | |
| Daraja test MSISDN noted | |
| Daraja callback URL registered | |
| Stripe key and webhook signing secret copied | |
| Stripe endpoint registered for `checkout.session.completed` | |
| PayPal credentials copied | |
| PayPal webhook registered for the two events | |
| Bank details added | |
| Every credential set with `wrangler secret put` | |
| A test payment shows `"live": true` | |
| The transaction reaches `completed` after the callback | |
| The booking is marked as paid | |
| Live credentials prepared for the launch | |
| Twilio account, number and senders set for WhatsApp and SMS (optional) | |