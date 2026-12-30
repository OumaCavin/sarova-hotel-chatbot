# Sarova Hilltop Hotel - Virtual Concierge Chatbot

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?style=for-the-badge&logo=flask&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-0.3-2E4053?style=for-the-badge&logo=langchain&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--3.5--Turbo-412991?style=for-the-badge&logo=openai&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Persistence-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Gunicorn](https://img.shields.io/badge/Gunicorn-Production-499848?style=for-the-badge&logo=gunicorn&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![HTML5](https://img.shields.io/badge/HTML5-CSS3-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![PWA](https://img.shields.io/badge/PWA-Manifest-5A0FC8?style=for-the-badge&logo=googlechrome&logoColor=white)
[![CI/CD](https://img.shields.io/badge/CI%2FCD-GitHub_Actions-2088FF?style=for-the-badge&logo=github-actions&logoColor=white)](https://github.com/OumaCavin/sarova-hotel-chatbot/actions)
[![Render](https://img.shields.io/badge/Deploy_to_Render-461e10?style=for-the-badge&logo=render&logoColor=white)](https://render.com/new?template=https%3A%2F%2Fgithub.com%2FOumaCavin%2Fsarova-hotel-chatbot)
[![Railway](https://img.shields.io/badge/Deploy_to_Railway-4B44AC?style=for-the-badge&logo=railway&logoColor=white)](https://railway.app/new?template=https%3A%2F%2Fgithub.com%2FOumaCavin%2Fsarova-hotel-chatbot)
[![Fly.io](https://img.shields.io/badge/Deploy_to_Fly.io-9b2cfa?style=for-the-badge&logo=fly&logoColor=white)](https://fly.io/launch?repository=https%3A%2F%2Fgithub.com%2FOumaCavin%2Fsarova-hotel-chatbot)

![Nairobi Skyline](images/featured.jpg)
*Nairobi, Kenya - Home of Sarova Hilltop Hotel*

---

## Live Demo

**Hosted demo:** https://srvvp4768h8pj.space.mcode.io

The hosted build runs the full concierge experience, including instant booking with all four
payment methods, without needing a backend account. Run it in **Demo** mode to explore the
interface, or deploy your own instance below to connect the Flask backend.

| Deployment | URL | What you get |
|------------|-----|--------------|
| **Hosted static demo** | https://srvvp4768h8pj.space.mcode.io | Live now. Full UI, demo responses, no account needed |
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
the deployment never fails to boot.

---

## Architecture

The full diagram set lives in [`docs/diagrams/`](docs/diagrams) as pure Mermaid files, which
GitHub renders directly.

```mermaid
flowchart TB
    subgraph Guest["Guest Experience"]
        Browser["Web Browser<br/>Chat Interface"]
        Mobile["Mobile Browser<br/>Responsive Layout"]
        Analytics["Analytics Dashboard<br/>/analytics"]
    end

    subgraph Edge["Edge / Platform"]
        Render["Render<br/>Python Web Service"]
        Railway["Railway<br/>Nixpacks Build"]
        Fly["Fly.io<br/>Container Deployment"]
        Static["Static Hosting<br/>CDN Delivered Demo"]
    end

    subgraph App["Application Tier"]
        Flask["Flask Application<br/>02_03_flask_app.py"]
        Limiter["Rate Limiter<br/>Flask-Limiter"]
        Templates["Jinja Templates<br/>templates/"]
    end

    subgraph Services["Domain Services"]
        Booking["Booking Service<br/>booking.py"]
        Payments["Payment Service<br/>payments.py"]
        AnalyticsSvc["Analytics Service<br/>analytics.py"]
        Notifications["Notification Service<br/>notifications.py"]
        Translations["Translation Service<br/>translations.py"]
        Database["Persistence Layer<br/>database.py"]
    end

    subgraph Intelligence["Intelligence"]
        LangChain["LangChain<br/>Prompt Orchestration"]
        OpenAI["OpenAI API<br/>gpt-3.5-turbo"]
        KB["Hotel Knowledge Base<br/>data/Sarova-Hotel.txt"]
    end

    subgraph Gateways["External Gateways"]
        Daraja["Safaricom Daraja<br/>M-Pesa STK Push"]
        Stripe["Card Processing"]
        PayPal["PayPal REST API"]
        Equity["Equity Bank Kenya"]
        Twilio["Twilio<br/>WhatsApp and SMS"]
    end

    Browser --> Flask
    Mobile --> Flask
    Analytics --> Flask
    Flask --> Templates
    Flask --> Limiter
    Render --> Flask
    Railway --> Flask
    Fly --> Flask
    Static --> Browser
    Flask --> Booking
    Flask --> Payments
    Flask --> AnalyticsSvc
    Flask --> Notifications
    Flask --> Translations
    Flask --> LangChain
    LangChain --> OpenAI
    LangChain --> KB
    Booking --> Database
    Payments --> Database
    AnalyticsSvc --> Database
    Payments --> Daraja
    Payments --> Stripe
    Payments --> PayPal
    Payments --> Equity
    Notifications --> Twilio
```

### Diagram index

| Diagram | File |
|---------|------|
| System architecture | [`system-architecture.mmd`](docs/diagrams/system-architecture.mmd) |
| Component breakdown | [`component-diagram.mmd`](docs/diagrams/component-diagram.mmd) |
| Chat request sequence | [`request-sequence.mmd`](docs/diagrams/request-sequence.mmd) |
| Booking flow | [`booking-flow.mmd`](docs/diagrams/booking-flow.mmd) |
| Payment flow | [`payment-flow.mmd`](docs/diagrams/payment-flow.mmd) |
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
    Root --> Tests["tests/"]
    Root --> Workflows[".github/workflows/"]
    Root --> Docs["docs/"]
    Root --> RootFiles["Repository root"]

    Data --> DataKb["Sarova-Hotel.txt<br/>Hotel knowledge base"]
    Scripts --> ScriptsApp["02_03_flask_app.py<br/>Web application"]
    Scripts --> ScriptsDomain["booking.py payments.py<br/>analytics.py notifications.py translations.py database.py"]
    Scripts --> ScriptsOps["smoke_test.py<br/>build_demo.py"]
    Templates --> TplChat["index.html<br/>Chat interface"]
    Demo --> DemoChat["chat.html<br/>Static concierge"]
    Static --> StaticSw["sw.js<br/>Offline shell"]
    Tests --> TestChatbot["test_chatbot.py"]
    Workflows --> WfCi["ci.yml<br/>Lint test smoke build scan"]
    Docs --> DocsDiagrams["diagrams/<br/>Mermaid architecture set"]
    Docs --> DocsScreenshots["screenshots/<br/>Application captures"]
    RootFiles --> RootConfig["render.yaml railway.json fly.toml<br/>Dockerfile docker-compose.yml"]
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
- **WhatsApp and SMS notifications** through Twilio
- **Analytics dashboard** tracking conversations, sentiment, languages, top queries and daily trends
- **Multi-language support** with accent-insensitive whole-word language detection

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

### Installation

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

### Docker

```bash
docker compose up -d          # app + redis rate limiter
# or
docker build -t sarova-chatbot .
docker run -p 5000:5000 -e OPENAI_API_KEY=your_key sarova-chatbot
```

### Static demo only

The demo folder is a self-contained build that runs without a backend:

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
| `MPESA_API_KEY` | Safaricom Daraja API key | No |
| `MPESA_SHORTCODE` | M-Pesa shortcode (default `174379`) | No |
| `MPESA_PASSKEY` | M-Pesa passkey | No |
| `MPESA_CALLBACK_URL` | M-Pesa callback URL | No |
| `STRIPE_API_KEY` | Stripe API key | No |
| `PAYPAL_CLIENT_ID` | PayPal client ID | No |
| `PAYPAL_CLIENT_SECRET` | PayPal client secret | No |
| `PAYPAL_MODE` | `sandbox` or `live` (default `sandbox`) | No |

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

### Example

```bash
curl -X POST http://localhost:5000/api/payments/initiate \
  -H "Content-Type: application/json" \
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
```

The smoke test boots the application, exercises every public endpoint, creates a booking,
starts a transaction in each of the four payment methods and reports a pass or fail for each
check. It runs in CI on every push.

---

## CI/CD

| Workflow | Purpose |
|----------|---------|
| `ci.yml` | Lint (black, isort, flake8), unit tests with coverage, application smoke test, Docker build, Trivy scan |
| `deploy-render.yml` | Triggers the Render deploy hook and verifies the live service answers |
| `deploy-railway.yml` | Uploads the project to Railway with the CLI |
| `deploy-fly.yml` | Deploys to Fly.io with the official `flyctl` binary |
| `deploy-huggingface.yml` | Syncs the application into a Hugging Face Space |

**Render is the primary deployment target.** `render.yaml` provisions the service, its
environment variables and the automatic deploy behaviour, so a push to `main` deploys
without further configuration. Add `RENDER_DEPLOY_HOOK_URL` as a repository secret to let the
workflow trigger and verify the deployment.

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