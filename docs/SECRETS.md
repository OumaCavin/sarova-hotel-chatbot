# Secrets, Environment Variables and Credentials

This project keeps its secrets in three different places, and mixing them up is
the most common cause of a deployment that starts but cannot take a payment.

| Where | Used for | Set with |
|-------|----------|-----------|
| **GitHub repository secrets** | The continuous integration pipeline only | Repository settings, Actions, Secrets |
| **Cloudflare Worker secrets** | The payment credentials the edge deployment uses at runtime | `wrangler secret put` |
| **Flask environment variables** | The payment credentials the container deployments use at runtime | Your platform's environment settings |

**A payment credential must never be stored in a GitHub repository secret when
it is needed at runtime.** The Worker and the Flask application read their
credentials from their own runtime environment. A GitHub secret is only visible
to the workflow that runs the deployment.

The complete ordered setup, from creating the accounts to verifying a live
payment, is in [SETUP.md](SETUP.md).

---

## 1. GitHub repository secrets

Add these under **Settings, Secrets and variables, Actions, New repository
secret**. Only the first two are needed for the primary deployment.

### Required for the Cloudflare Workers deployment

| Secret | Purpose | Where to get it |
|--------|---------|-----------------|
| `CLOUDFLARE_API_TOKEN` | Authenticates the deployment and the KV namespace | Cloudflare dashboard, My Profile, API Tokens, Create Token |
| `CLOUDFLARE_ACCOUNT_ID` | The account the Worker belongs to | Cloudflare dashboard, Workers and Pages, Overview |

### The API token needs these permissions

| Permission | Access | Why |
|------------|--------|-----|
| Workers Scripts | Edit | Uploads the Worker |
| Workers KV Storage | Edit | Creates and writes the booking and transaction namespace |
| Workers Tail | Read | Reads the Worker log when a deployment misbehaves |

### Optional, for the other deployment targets

| Secret | Used by | Purpose |
|--------|---------|---------|
| `DOCKER_USERNAME` | ci.yml | Docker Hub account for the image build |
| `DOCKER_PASSWORD` | ci.yml | Docker Hub token |
| `RENDER_DEPLOY_HOOK_URL` | deploy-render.yml | Triggers the Render deployment |
| `RENDER_SERVICE_ID` | deploy-render.yml | Render service identifier |
| `RENDER_API_KEY` | deploy-render.yml | Render API key |
| `RAILWAY_TOKEN` | deploy-railway.yml | Railway API token |
| `FLY_API_TOKEN` | deploy-fly.yml | Fly.io API token |
| `HF_TOKEN` | deploy-huggingface.yml | Hugging Face write token |
| `OPENAI_API_KEY` | optional | Live model answers instead of the knowledge base fallback |

### Secrets that must never be added here

`MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`, `MPESA_PASSKEY`,
`STRIPE_API_KEY`, `STRIPE_WEBHOOK_SECRET`, `PAYPAL_CLIENT_SECRET` and
`BANK_WEBHOOK_SECRET` belong to the runtime environment of the deployment, not
to the pipeline. Adding them here would not make the running application able
to take a payment.

---

## 2. Cloudflare Worker secrets

The edge deployment reads the payment credentials from its own environment.
Set them with the Wrangler CLI, which encrypts them before they leave your
machine:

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

`wrangler secret put` asks for the value interactively. It never appears in a
shell history, in the repository or in a build log.

To confirm what is configured without revealing any value:

```bash
npx wrangler secret list
```

### M-Pesa, Safaricom Daraja

| Variable | Required | Where to get it |
|----------|----------|-----------------|
| `MPESA_CONSUMER_KEY` | yes | Daraja portal, App, Credentials |
| `MPESA_CONSUMER_SECRET` | yes | Daraja portal, App, Credentials |
| `MPESA_SHORTCODE` | yes | The Paybill or Till number, shown on the Daraja dashboard |
| `MPESA_PASSKEY` | yes | Daraja portal, App, Credentials, Passkey |
| `MPESA_CALLBACK_URL` | yes | The public URL of our webhook, see below |
| `MPESA_ENVIRONMENT` | no | `sandbox` (default) or `live` |
| `MPESA_TRANSACTION_TYPE` | no | `CustomerPayBillOnline` (default) |
| `MPESA_PARTY_B` | no | Defaults to the shortcode |

The guest phone number must be in the form `2547XXXXXXXX`. A local number
such as `0712345678` is converted automatically.

In sandbox the prompt is only delivered to the test MSISDN published in the
Daraja portal, usually `254708374149` or `254708375150`. A real phone
number receives nothing while the environment is `sandbox`.

### Card, Stripe

| Variable | Required | Where to get it |
|----------|----------|-----------------|
| `STRIPE_API_KEY` | yes | Stripe dashboard, Developers, API keys, Secret key |
| `STRIPE_WEBHOOK_SECRET` | yes | Stripe dashboard, the webhook endpoint, Signing secret |
| `STRIPE_CURRENCY` | no | `usd` (default) |

The guest pays on a Stripe hosted page, so no publishable key is needed. The
application never sees a card number.

### PayPal

| Variable | Required | Where to get it |
|----------|----------|-----------------|
| `PAYPAL_CLIENT_ID` | yes | PayPal developer dashboard, My apps, Credentials |
| `PAYPAL_CLIENT_SECRET` | yes | PayPal developer dashboard, My apps, Credentials |
| `PAYPAL_MODE` | no | `sandbox` (default) or `live` |
| `PAYPAL_CURRENCY` | no | `USD` (default) |

### Bank transfer

| Variable | Required | Where to get it |
|----------|----------|-----------------|
| `BANK_NAME` | yes | Your bank |
| `BANK_ACCOUNT_NAME` | yes | Your bank |
| `BANK_ACCOUNT_NUMBER` | yes | Your bank |
| `BANK_SWIFT_CODE` | no | Your bank |
| `BANK_WEBHOOK_SECRET` | no | Any long random value, shared with your reconciliation service |

### Shared

| Variable | Default | Purpose |
|----------|---------|---------|
| `PAYMENT_FX_RATE_KES_TO_USD` | `0.0077` | Converts shillings into the Stripe and PayPal currency |

### The Workers KV binding

The Worker stores its bookings, transactions and analytics in a Workers KV
namespace bound as `SAROVA_KV`. The deployment workflow creates the namespace
named `sarova-concierge` and binds it automatically, so there is nothing to
set by hand. The binding name is fixed in `worker/prepare-config.sh` and in
`wrangler.toml`.

---

## 3. Flask environment variables

The container deployments read exactly the same variables. Set them in the
environment of your Render service, your Railway project or your Fly.io
application, using the names in the tables above.

```bash
export MPESA_CONSUMER_KEY=...
export MPESA_CONSUMER_SECRET=...
export MPESA_SHORTCODE=174379
export MPESA_PASSKEY=...
export MPESA_CALLBACK_URL=https://your-domain/api/payments/webhook/mpesa
export STRIPE_API_KEY=sk_live_...
export STRIPE_WEBHOOK_SECRET=whsec_...
export PAYPAL_CLIENT_ID=...
export PAYPAL_CLIENT_SECRET=...
```

---

## 4. Webhook URLs to register with each provider

Point each provider at the webhook that matches your deployment.

| Provider | Webhook URL |
|----------|-------------|
| Safaricom Daraja | `https://<your-domain>/api/payments/webhook/mpesa` |
| Stripe | `https://<your-domain>/api/payments/webhook/stripe` |
| PayPal | `https://<your-domain>/api/payments/webhook/paypal` |
| Bank reconciliation | `https://<your-domain>/api/payments/webhook/bank` |

For the hosted edge deployment the domain is
`https://sarova-hotel-chatbot.cavin-otieno012.workers.dev`, so the M-Pesa
callback is:

```
https://sarova-hotel-chatbot.cavin-otieno012.workers.dev/api/payments/webhook/mpesa
```

The Stripe webhook should listen for `checkout.session.completed`. The PayPal
webhook should listen for `CHECKOUT.ORDER.APPROVED` and
`PAYMENT.CAPTURE.COMPLETED`.

**Creating the endpoints**

| Provider | Where | What to copy afterwards |
|----------|-------|---------------------------|
| Safaricom Daraja | Daraja portal, App, Callback URL | Save the URL in the app and send it in every STK push |
| Stripe | Dashboard, Developers, Webhooks, Add endpoint | The **Signing secret** of that endpoint, not the API key |
| PayPal | Developer dashboard, My Apps, App, Webhooks, Add webhook | Nothing, the app credentials verify the signature |
| Bank | Your own reconciliation service | The shared secret you chose |

---

## 5. What happens without credentials

A deployment with no payment credentials still starts, still answers questions
and still creates bookings. Every payment method returns a clearly labelled
simulation and the response carries `"live": false` so the distinction is
visible in the API response and in the concierge message the guest sees.

As soon as the credentials for a method are present, that method performs a
real provider call and the response carries `"live": true`.

The health endpoint reports which mode each deployment is in:

```bash
curl https://sarova-hotel-chatbot.cavin-otieno012.workers.dev/health
```

```json
{
  "services": {
    "response_mode": "knowledge_base",
    "storage": "workers-kv"
  }
}
```

---

## 6. Accessing the analytics dashboard

The dashboard is a public page on every deployment. There is no separate login.

| Deployment | Dashboard URL |
|------------|----------------|
| Cloudflare Workers | https://sarova-hotel-chatbot.cavin-otieno012.workers.dev/analytics |
| Flask application | `https://<your-domain>/analytics` |

The chat header carries an analytics button that opens the same page, and the
raw metrics are available as JSON at `/analytics/data`.

| Metric | Where it comes from |
|--------|--------------------|
| Total conversations and messages | One analytics record per guest exchange |
| Sentiment breakdown | The sentiment the analyser assigned to each message |
| Language breakdown | The language detected in each message |
| Top queries | The most frequent guest questions |
| Daily trends | Conversations, messages and escalations over the last seven days |

Because the dashboard has no authentication it is reachable by anyone who has
the link. Restrict it with a Cloudflare Access policy or a platform level
access rule before you use it with real guest data.