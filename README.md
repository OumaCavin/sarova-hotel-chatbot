# Sarova Hilltop Hotel - Virtual Concierge Chatbot

An AI concierge for Sarova Hilltop Hotel in Westlands, Nairobi. It answers questions about
rooms, dining and local attractions, takes instant bookings, handles four payment methods and
escalates unhappy guests to a human. It runs on Cloudflare Workers at the edge, and on Render,
Railway, Fly.io or Hugging Face Spaces as a containerised Flask service.

---

## Technology

| | | | | | |
|:--|:--|:--|:--|:--|:--|
| ![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white) | ![Flask](https://img.shields.io/badge/Flask-3.1-000000?style=for-the-badge&logo=flask&logoColor=white) | ![LangChain](https://img.shields.io/badge/LangChain-0.3-2E4053?style=for-the-badge&logo=langchain&logoColor=white) | ![OpenAI](https://img.shields.io/badge/OpenAI-GPT--3.5--Turbo-1a1a1a?style=for-the-badge) | ![SQLite](https://img.shields.io/badge/SQLite-Persistence-003B57?style=for-the-badge&logo=sqlite&logoColor=white) | ![Cloudflare](https://img.shields.io/badge/Cloudflare-Workers-F6821F?style=for-the-badge&logo=cloudflare&logoColor=white) |
| ![JavaScript](https://img.shields.io/badge/JavaScript-ES6-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black) | ![HTML5](https://img.shields.io/badge/HTML5-CSS3-E34F26?style=for-the-badge&logo=html5&logoColor=white) | ![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white) | ![Gunicorn](https://img.shields.io/badge/Gunicorn-Production-499848?style=for-the-badge&logo=gunicorn&logoColor=white) | ![PWA](https://img.shields.io/badge/PWA-Manifest-5A0FC8?style=for-the-badge&logo=googlechrome&logoColor=white) | [![CI/CD](https://img.shields.io/badge/CI%2FCD-GitHub_Actions-2088FF?style=for-the-badge&logo=github-actions&logoColor=white)](https://github.com/OumaCavin/sarova-hotel-chatbot/actions) |

## Deploy

| | | | |
|:--|:--|:--|:--|
| [![Deploy to Cloudflare Workers](https://img.shields.io/badge/Deploy_to_Cloudflare-Workers-F6821F?style=for-the-badge&logo=cloudflare&logoColor=white)](https://github.com/OumaCavin/sarova-hotel-chatbot/actions) | [![Deploy to Render](https://img.shields.io/badge/Deploy_to_Render-461E10?style=for-the-badge&logo=render&logoColor=white)](https://render.com/new?template=https%3A%2F%2Fgithub.com%2FOumaCavin%2Fsarova-hotel-chatbot) | [![Deploy to Railway](https://img.shields.io/badge/Deploy_to_Railway-0B7285?style=for-the-badge&logo=railway&logoColor=white)](https://railway.app/new?template=https%3A%2F%2Fgithub.com%2FOumaCavin%2Fsarova-hotel-chatbot) | [![Deploy to Fly.io](https://img.shields.io/badge/Deploy_to_Fly.io-1a3a2f?style=for-the-badge&logo=flydotio&logoColor=white)](https://fly.io/launch?repository=https%3A%2F%2Fgithub.com%2FOumaCavin%2Fsarova-hotel-chatbot) |

![Nairobi Skyline](images/featured.jpg)
*Nairobi, Kenya - Home of Sarova Hilltop Hotel*

---

## Live Demo

**Cloudflare Workers:** https://sarova-hotel-chatbot.cavin-otieno012.workers.dev

The edge deployment serves the complete concierge: the interface, the knowledge base answers,
room availability, instant bookings and all four payment methods. Bookings, transactions and
analytics are kept in Workers KV, so state survives between requests and isolates.

| Deployment | URL | What you get |
|------------|-----|--------------|
| **Cloudflare Workers** | https://sarova-hotel-chatbot.cavin-otieno012.workers.dev | Primary target. Full interface and API at the edge, KV backed |
| Render | [Launch from template](https://render.com/new?template=https%3A%2F%2Fgithub.com%2FOumaCavin%2Fsarova-hotel-chatbot) | Flask backend with `render.yaml` and auto-deploy |
| Railway | [Launch from template](https://railway.app/new?template=https%3A%2F%2Fgithub.com%2FOumaCavin%2Fsarova-hotel-chatbot) | Flask backend with Nixpacks |
| Fly.io | [Launch from template](https://fly.io/launch?repository=https%3A%2F%2Fgithub.com%2FOumaCavin%2Fsarova-hotel-chatbot) | Flask backend in a container |
| Hugging Face Spaces | [oumacavin/sarova-chatbot](https://huggingface.co/spaces/oumacavin/sarova-chatbot) | Container build on Spaces |

> Add `OPENAI_API_KEY` as an environment variable on your own instance to switch the concierge
> from the local knowledge-base fallback to live model answers.

### Screenshots

| | |
|---|---|
| ![Chat interface](docs/screenshots/chat-interface-light.png) | ![Dark mode](docs/screenshots/chat-interface-dark.png) |
| *Concierge answering in light theme, live mode enabled* | *Dark theme with the same conversation* |
| ![Booking modal](docs/screenshots/booking-modal-payment-methods.png) | ![Analytics](docs/screenshots/analytics-dashboard.png) |
| *Instant booking with M-Pesa, Card, PayPal and Bank Transfer* | *Analytics dashboard at `/analytics`* |
| ![Mobile](docs/screenshots/mobile-chat-interface.png) | ![Mobile booking](docs/screenshots/mobile-booking-modal.png) |
| *Responsive layout on a 390px viewport* | *Booking flow on mobile* |

---

## Overview

A virtual concierge for Sarova Hilltop Hotel, a luxury hotel in Westlands, Nairobi. The
concierge answers questions about rooms, dining, facilities and local attractions, takes
instant bookings, processes payments in four currencies and methods, and escalates
unhappy guests to a human.

The application works with or without an OpenAI key. When a key is configured the answers
come from the model; when it is not, the concierge falls back to the hotel knowledge base so
the deployment never fails to boot. The edge deployment always answers from the knowledge base,
because it runs without a Python runtime.

---

## Design system

The interface uses an African safari palette built on deep forest green and gold, with
terracotta and sunset accents. There are no purple or violet gradients anywhere in the
interface or in this documentation.

| Token | Light | Dark | Use |
|-------|-------|------|-----|
| `--primary-dark` | `#1a3a2f` | `#0a1f15` | Header, concierge identity, dark surfaces |
| `--primary-green` | `#2d5a3d` | `#1a4230` | Buttons, accents, active states |
| `--primary-gold` | `#c9a962` | `#d4b574` | Highlights, links, the send action |
| `--accent-terracotta` | `#c75b39` | `#d4714f` | Warm accents, escalations |
| `--accent-sunset` | `#e07b53` | `#e8936a` | Secondary highlights |
| `--off-white` | `#f8f6f3` | `#0d0d0d` | Page and chat background |
| `--light-gray` | `#e8e6e3` | `#2d2d2d` | Borders and dividers |
| `--medium-gray` | `#9a9590` | `#707070` | Secondary text |
| `--dark-gray` | `#3d3a37` | `#e8e8e8` | Body text |
| `--black` | `#1a1a1a` | `#ffffff` | Maximum contrast text |
| `--sentiment-positive` | `#28a745` | `#28a745` | Positive sentiment badge |
| `--sentiment-negative` | `#dc3545` | `#dc3545` | Negative sentiment badge |
| `--sentiment-escalate` | `#ffc107` | `#ffc107` | Escalation badge |

Gradients are limited to the gold and terracotta brand ramps and the semantic sentiment bars.
Both themes are declared once as custom properties, so a palette change is a single edit.

---

## Architecture

The full diagram set lives in [`docs/diagrams/`](docs/diagrams) as pure Mermaid files, which
GitHub renders directly.

```mermaid
flowchart TB
    subgraph Edge["Cloudflare Edge"]
        Worker["Worker<br/>sarova-hotel-chatbot"]
        Assets["Static Assets<br/>interface and knowledge base"]
        KV[("Workers KV<br/>bookings, transactions, analytics")]
    end

    subgraph Guest["Guest"]
        Browser["Web Browser<br/>Chat and booking"]
        Mobile["Mobile Browser"]
    end

    subgraph Engine["Concierge Engine"]
        Intent["Intent and language<br/>Accent insensitive matching"]
        Retrieve["Section retrieval<br/>Weighted keyword scoring"]
        Fallback["Knowledge base answer"]
    end

    subgraph Domain["Domain"]
        Booking["Availability and bookings"]
        Payment["Payment engine<br/>M-Pesa, card, PayPal, bank"]
        Analytics["Metrics"]
    end

    Browser --> Worker
    Mobile --> Worker
    Worker --> Assets
    Worker --> Intent
    Intent --> Retrieve
    Retrieve --> Fallback
    Worker --> Booking
    Worker --> Payment
    Worker --> Analytics
    Worker --> KV
```

### Diagram index

| Diagram | File |
|---------|------|
| Edge deployment | [`edge-deployment.mmd`](docs/diagrams/edge-deployment.mmd) |
| System architecture | [`system-architecture.mmd`](docs/diagrams/system-architecture.mmd) |
| Component breakdown | [`component-diagram.mmd`](docs/diagrams/component-diagram.mmd) |
| Chat request sequence | [`request-sequence.mmd`](docs/diagrams/request-sequence.mmd) |
| Booking flow | [`booking-flow.mmd`](docs/diagrams/booking-flow.mmd) |
| Payment flow | [`payment-flow.mmd`](docs/diagrams/payment-flow.mmd) |
| Payment webhooks | [`payment-webhooks.mmd`](docs/diagrams/payment-webhooks.mmd) |
| CI/CD pipeline | [`ci-cd-pipeline.mmd`](docs/diagrams/ci-cd-pipeline.mmd) |
| Deployment topology | [`deployment-topology.mmd`](docs/diagrams/deployment-topology.mmd) |
| Data model | [`data-model.mmd`](docs/diagrams/data-model.mmd) |
| Language routing | [`language-routing.mmd`](docs/diagrams/language-routing.mmd) |
| Repository layout | [`project-structure.mmd`](docs/diagrams/project-structure.mmd) |

### Repository layout

```mermaid
flowchart TD
    Root["sarova-hotel-chatbot"] --> Data["data/"]
    Root --> Scripts["scripts/"]
    Root --> Templates["templates/"]
    Root --> Demo["demo/"]
    Root --> Static["static/"]
    Root --> Worker["worker/"]
    Root --> Tests["tests/"]
    Root --> Workflows[".github/workflows/"]
    Root --> Docs["docs/"]
    Root --> RootFiles["Repository root"]

    Data --> DataKb["Sarova-Hotel.txt<br/>Hotel knowledge base"]
    Scripts --> ScriptsApp["02_03_flask_app.py<br/>Web application"]
    Scripts --> ScriptsDomain["booking.py payments.py<br/>analytics.py notifications.py translations.py database.py"]
    Scripts --> ScriptsOps["smoke_test.py feature_test.py<br/>build_demo.py"]
    Templates --> TplChat["index.html<br/>Chat interface"]
    Demo --> DemoChat["chat.html<br/>Static concierge"]
    Static --> StaticSw["sw.js<br/>Offline shell"]
    Worker --> WorkerSrc["src/index.js<br/>Edge API"]
    Worker --> WorkerCfg["wrangler.toml"]
    Tests --> TestChatbot["test_chatbot.py"]
    Workflows --> WfCi["ci.yml<br/>Lint test smoke build scan"]
    Workflows --> WfCloudflare["deploy-cloudflare.yml"]
    Docs --> DocsDiagrams["diagrams/<br/>Mermaid architecture set"]
    Docs --> DocsScreenshots["screenshots/<br/>Application captures"]
    RootFiles --> RootConfig["wrangler.toml render.yaml railway.json<br/>fly.toml Dockerfile docker-compose.yml"]
    RootFiles --> RootPy["pyproject.toml<br/>requirements.txt"]
```

---

## Features

### Core
- Context-aware answers using hotel-specific information
- Professional concierge persona ("Sam")
- Conversation history and memory
- Sentiment analysis with escalation triggers
- Swahili language support, plus French, German, Spanish and Arabic detection
- File upload for booking inquiries
- **Offline knowledge-base fallback**, so the app boots and answers without an API key

### Advanced
- **Instant booking** with room selection, availability checks and confirmation codes
- **Payment system** with 4 methods: M-Pesa, Credit Card, PayPal, Bank Transfer
- **Real provider integrations**: Safaricom Daraja STK Push, Stripe Checkout, PayPal Orders and bank transfer reconciliation, each with a signed webhook
- **WhatsApp and SMS notifications** through Twilio
- **Analytics dashboard** tracking conversations, sentiment, languages, top queries and daily trends
- **Multi-language support** with accent-insensitive whole-word language detection
- **Edge deployment** on Cloudflare Workers with Workers KV for bookings, transactions and analytics

### UI/UX
- African safari-inspired design
- Dark and light themes
- Responsive, mobile-first layout
- Real-time typing indicators and quick action buttons
- Sentiment badges and connection status indicator
- File drag-and-drop support
- Booking modal with room selection and dynamic payment instructions
- Installable progressive web app with an offline service worker

### Security
- Rate limiting (100 per minute, 500 per hour)
- Input sanitization that strips script, style and embedded content
- SQL injection prevention through parameterised queries
- Non-root Docker deployment
- Trivy vulnerability scanning in CI

---

## Quick Start

### Prerequisites

- Python 3.11 or newer
- Optional: an OpenAI API key

### Setup guide

| Guide | Covers |
|-------|---------|
| [docs/SETUP.md](docs/SETUP.md) | Turning on real payments and notifications, step by step, from creating the accounts to verifying a live transaction |
| [docs/SECRETS.md](docs/SECRETS.md) | Every credential, where it goes and which dashboard it comes from |
| [docs/PAYMENTS.md](docs/PAYMENTS.md) | How the four providers work and how the webhooks are verified |

### Flask application

```bash
git clone https://github.com/OumaCavin/sarova-hotel-chatbot.git
cd sarova-hotel-chatbot
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
export OPENAI_API_KEY=your_api_key_here   # optional
python scripts/02_03_flask_app.py
```

Open http://localhost:5000. The concierge answers immediately; add `OPENAI_API_KEY` to switch
from the knowledge base to live model responses.

### Cloudflare Worker

```bash
npm install --prefix worker
export CLOUDFLARE_API_TOKEN=your_token
export CLOUDFLARE_ACCOUNT_ID=your_account_id
bash worker/deploy.sh
```

The script builds the static assets, provisions the Workers KV namespace on demand and
publishes the Worker.

### Docker

```bash
docker compose up -d          # app + redis rate limiter
# or
docker build -t sarova-chatbot .
docker run -p 5000:5000 -e OPENAI_API_KEY=your_key sarova-chatbot
```

### Static demo only

```bash
python scripts/build_demo.py   # assembles dist/
```

---

## Configuration

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key. Omit to use the knowledge-base fallback | No |
| `OPENAI_MODEL` | Model name (default `gpt-3.5-turbo`) | No |
| `SECRET_KEY` | Flask secret key (auto-generated when absent) | No |
| `FLASK_DEBUG` | Enable Flask debug mode | No |
| `PORT` | Server port (default `5000`) | No |
| `RATE_LIMIT_STORAGE_URI` | Rate limiter backend (default `memory://`, use `redis://host:6379` in production) | No |
| `DATABASE_PATH` | SQLite database location (default `data/chatbot.db`) | No |
| `TWILIO_ACCOUNT_SID` | Twilio Account SID | No |
| `TWILIO_AUTH_TOKEN` | Twilio Auth Token | No |
| `TWILIO_WHATSAPP_FROM` | Twilio WhatsApp number, e.g. `whatsapp:+14155238886` | No |
| `TWILIO_SMS_FROM` | Twilio SMS number | No |
| `HOTEL_PHONE` | Hotel contact number (default `+254 708 101 604`) | No |
| `MPESA_CONSUMER_KEY` | Safaricom Daraja consumer key | For M-Pesa |
| `MPESA_CONSUMER_SECRET` | Safaricom Daraja consumer secret | For M-Pesa |
| `MPESA_SHORTCODE` | Daraja Paybill or Till number (default `174379`) | For M-Pesa |
| `MPESA_PASSKEY` | Daraja passkey | For M-Pesa |
| `MPESA_CALLBACK_URL` | Public URL of the M-Pesa webhook | For M-Pesa |
| `MPESA_ENVIRONMENT` | `sandbox` (default) or `live` | No |
| `MPESA_TRANSACTION_TYPE` | `CustomerPayBillOnline` (default) | No |
| `MPESA_PARTY_B` | Defaults to the shortcode | No |
| `STRIPE_API_KEY` | Stripe secret key | For card |
| `STRIPE_WEBHOOK_SECRET` | Signing secret of the Stripe webhook endpoint | For card |
| `STRIPE_CURRENCY` | `usd` (default) | No |
| `PAYPAL_CLIENT_ID` | PayPal REST application client id | For PayPal |
| `PAYPAL_CLIENT_SECRET` | PayPal REST application secret | For PayPal |
| `PAYPAL_MODE` | `sandbox` (default) or `live` | No |
| `PAYPAL_CURRENCY` | `USD` (default) | No |
| `BANK_NAME` | Bank name shown to the guest | For bank transfer |
| `BANK_ACCOUNT_NAME` | Account name shown to the guest | For bank transfer |
| `BANK_ACCOUNT_NUMBER` | Account number shown to the guest | For bank transfer |
| `BANK_SWIFT_CODE` | Swift or BIC code | No |
| `BANK_WEBHOOK_SECRET` | Shared secret for the reconciliation callback | No |
| `PAYMENT_FX_RATE_KES_TO_USD` | Shillings to dollars (default `0.0077`) | No |

### Payment provider credentials

The payment methods call the real providers whenever the credentials are
present. Without them each method returns a clearly labelled simulation, so a
fresh clone still demonstrates the whole booking flow.

| Method | Credentials | Webhook path |
|--------|-------------|--------------|
| M-Pesa | `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`, `MPESA_SHORTCODE`, `MPESA_PASSKEY`, `MPESA_CALLBACK_URL` | `/api/payments/webhook/mpesa` |
| Card | `STRIPE_API_KEY`, `STRIPE_WEBHOOK_SECRET` | `/api/payments/webhook/stripe` |
| PayPal | `PAYPAL_CLIENT_ID`, `PAYPAL_CLIENT_SECRET`, `PAYPAL_MODE` | `/api/payments/webhook/paypal` |
| Bank | `BANK_NAME`, `BANK_ACCOUNT_NAME`, `BANK_ACCOUNT_NUMBER`, `BANK_WEBHOOK_SECRET` | `/api/payments/webhook/bank` |

Card details are entered on a Stripe hosted page, so no card data ever reaches
this application and the deployment stays outside PCI-DSS scope.

The complete list, where each value comes from and where it has to be set is in
[docs/SECRETS.md](docs/SECRETS.md). The provider design is in
[docs/PAYMENTS.md](docs/PAYMENTS.md).

---

### Analytics dashboard

Access conversation insights at `/analytics`:

- Cloudflare Workers: https://sarova-hotel-chatbot.cavin-otieno012.workers.dev/analytics
- Flask deployment: `https://<your-domain>/analytics`

The chat header carries an analytics button that opens the same page, and the
raw metrics are available as JSON at `/analytics/data`.

- Total conversations and messages
- Sentiment breakdown
- Language distribution
- Top queries
- Daily trends over the last seven days

The dashboard is a public page with no login. Restrict it with a Cloudflare
Access policy or a platform access rule before you use it with real guest data.

---

## API Reference

### Core

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Chat interface |
| `/analytics` | GET | Analytics dashboard |
| `/analytics/data` | GET | Dashboard metrics |
| `/chatbot` | POST | Send a message to the concierge |
| `/history` | GET | Conversation history |
| `/history/clear` | POST | Clear conversation history |
| `/upload` | POST | Upload a booking inquiry (5 MB limit) |
| `/health` | GET | Health check with service status |

### Booking

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/rooms` | GET | Available room types |
| `/api/availability` | POST | Check availability for a date range |
| `/api/rooms/available` | GET | Available rooms for a date range |
| `/api/bookings` | POST | Create a booking |
| `/api/bookings/<id>` | GET | Booking details |
| `/api/bookings/<id>/cancel` | POST | Cancel a booking |
| `/api/bookings/instant` | POST | Instant booking with payment |

### Payments

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/payments/methods` | GET | List all available payment methods |
| `/api/payments/initiate` | POST | Initiate a payment for a booking |
| `/api/payments/mpesa/status` | POST | Check M-Pesa STK push status |
| `/api/payments/paypal/execute` | POST | Complete a PayPal payment |
| `/api/payments/transaction/<id>` | GET | Transaction details |
| `/api/payments/booking/<id>` | GET | Payment status for a booking |
| `/api/payments/refund` | POST | Process a refund |

### Programmatic access

Cloudflare's browser integrity check is active on the edge deployment and rejects a small
number of automated user agents, including the default `Python-urllib` agent, with
`403 error code 1010`. Browsers, `curl` and the test suites in this repository are not
affected. If you need unrestricted programmatic access, turn the check off for the
`workers.dev` zone in the Cloudflare dashboard, or send a descriptive `User-Agent` header.

### Example

```bash
curl -X POST https://sarova-hotel-chatbot.cavin-otieno012.workers.dev/api/payments/initiate \\
  -H "Content-Type: application/json" \\
  -d '{
    "booking_id": "BK123456",
    "amount": 45000,
    "payment_method": "mpesa",
    "payment_details": { "phone": "254712345678" },
    "customer_info": {
      "name": "Cavin Otieno",
      "email": "cavin.otieno012@gmail.com"
    }
  }'
```

---

## Testing

```bash
# Unit tests
pytest tests/ -v

# With coverage
pytest tests/ -v --cov=scripts --cov-report=html

# Smoke test against a running instance
python scripts/smoke_test.py --base-url http://127.0.0.1:5000

# Full feature test with a written report
python scripts/feature_test.py --base-url https://sarova-hotel-chatbot.cavin-otieno012.workers.dev \\
    --report docs/TESTING.md
```

The smoke test boots the application, exercises every public endpoint, creates a booking,
starts a transaction in each of the four payment methods and reports a pass or fail for each
check. The feature test goes further and covers every user facing feature, including language
detection, sentiment, escalation, refunds and the analytics dashboard, then writes the result
to a markdown report.

The latest run is recorded in [`docs/TESTING.md`](docs/TESTING.md).

---

## CI/CD

| Workflow | Purpose |
|----------|---------|
| `ci.yml` | Lint (black, isort, flake8), unit tests with coverage, application smoke test, Docker build, Trivy scan |
| `deploy-cloudflare.yml` | Provisions the KV namespace, deploys the Worker and verifies the live service answers |
| `deploy-render.yml` | Triggers the Render deploy hook and verifies the live service answers |
| `deploy-railway.yml` | Uploads the project to Railway with the CLI |
| `deploy-fly.yml` | Deploys to Fly.io with the official `flyctl` binary |
| `deploy-huggingface.yml` | Syncs the application into a Hugging Face Space |

**Cloudflare Workers is the primary deployment target.** A push to `main` provisions the
Workers KV namespace if needed, publishes the Worker with the static assets and then checks
that the live deployment is healthy. The required repository secrets are
`CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`.

See [DEPLOYMENT.md](DEPLOYMENT.md) for step-by-step instructions on each platform.

---

## Contributing

Contributions are welcome. Please open an issue describing the change first, and keep commits
on the conventional format `<type>(<scope>): <description>`.

---

## Author

**Cavin Otieno** - [github.com/OumaCavin](https://github.com/OumaCavin)

---

## License

MIT License

---

## Contact

**Sarova Hilltop Hotel**
- Address: Hilltop Road, Westlands, Nairobi, Kenya
- Phone: +254 708 101 604
- Email: reservations@sarovahilltop.com

---

*Karibu Sana!* (Welcome Most!)

[![GitHub stars](https://img.shields.io/github/stars/OumaCavin/sarova-hotel-chatbot?style=social)](https://github.com/OumaCavin/sarova-hotel-chatbot)
[![GitHub forks](https://img.shields.io/github/forks/OumaCavin/sarova-hotel-chatbot?style=social)](https://github.com/OumaCavin/sarova-hotel-chatbot)
[![Follow on GitHub](https://img.shields.io/github/followers/OumaCavin?style=social)](https://github.com/OumaCavin)