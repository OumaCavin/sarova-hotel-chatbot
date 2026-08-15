# Sarova Hilltop Hotel - Virtual Concierge Chatbot

![Nairobi Skyline](images/featured.jpg)
*Nairobi, Kenya - Home of Sarova Hilltop Hotel*

---

## Quick Deployment

Deploy to your preferred platform with one click:

[![Deploy to Render](https://img.shields.io/badge/Deploy_to_Render-461e10?style=for-the-badge&logo=render&logoColor=white)](https://render.com/new?template=https%3A%2F%2Fgithub.com%2FOumaCavin%2Fsarova-hotel-chatbot)
[![Deploy to Railway](https://img.shields.io/badge/Deploy_to_Railway-4B44AC?style=for-the-badge&logo=railway&logoColor=white)](https://railway.app/new?template=https%3A%2F%2Fgithub.com%2FOumaCavin%2Fsarova-hotel-chatbot)
[![Deploy to Fly.io](https://img.shields.io/badge/Deploy_to_Fly.io-9b2cfa?style=for-the-badge&logo=fly&logoColor=white)](https://fly.io/launch?repository=https%3A%2F%2Fgithub.com%2FOumaCavin%2Fsarova-hotel-chatbot)

---

## Technology Stack

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-2.3-000000?style=for-the-badge&logo=flask&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-0.0.350-2E4053?style=for-the-badge&logo=python&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--3.5-412991?style=for-the-badge&logo=openai&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![HTML5](https://img.shields.io/badge/HTML5-CSS3-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CI/CD](https://img.shields.io/badge/GitHub_Actions-CI/CD-2088FF?style=for-the-badge&logo=github-actions&logoColor=white)

### Additional Technologies

| Category | Technology |
|----------|------------|
| **Web Framework** | Flask, Werkzeug |
| **LLM Orchestration** | LangChain, OpenAI SDK |
| **Data Processing** | PyMuPDF, BeautifulSoup4 |
| **Rate Limiting** | Flask-Limiter |
| **Testing** | pytest, pytest-flask, pytest-cov |
| **Production Server** | Gunicorn |
| **Containerization** | Docker, Docker Compose |

---

## Author

**Cavin Otieno**

---

## Overview

A personalized AI-powered chatbot for Sarova Hilltop Hotel, a luxury hotel in Nairobi, Kenya. The chatbot uses OpenAI's language models and LangChain to provide guests with information about hotel services, amenities, dining options, and local attractions.

---

## Live Demo

**Try it now** - Available deployments:

| Platform | URL | Status |
|----------|-----|--------|
| Render | `https://sarova-chatbot.onrender.com` | Coming Soon |
| Railway | `https://sarova-chatbot.up.railway.app` | Coming Soon |
| Fly.io | `https://sarova-chatbot.fly.dev` | Coming Soon |
| Hugging Face | `https://huggingface.co/spaces/oumacavin/sarova-chatbot` | Coming Soon |

> **Note**: Deploy to any platform above using the Quick Deployment buttons, then add your `OPENAI_API_KEY` as an environment variable.

---

## Features

### Core Features
- Context-aware responses using hotel-specific information
- Professional concierge persona ("Sam")
- Conversation history and memory
- Sentiment analysis with escalation triggers
- Swahili language support
- File upload for booking inquiries
- Offline fallback mode

### Advanced Features
- **WhatsApp/SMS Notifications**: Twilio integration for booking confirmations and escalation alerts
- **Analytics Dashboard**: Track conversations, sentiment, top queries, and daily trends at `/analytics`
- **Multi-Language Support**: Automatic detection and responses in English, Swahili, French, German, Spanish, Chinese, and Arabic
- **Booking System**: Room availability checking, reservations, and booking management
- **Payment System**: 4 integrated payment methods (M-Pesa, Credit Card, PayPal, Bank Transfer)

### UI/UX Features
- Modern African safari-themed design
- Responsive mobile-friendly layout
- Real-time typing indicators
- Quick action buttons
- Sentiment badges
- Connection status indicator
- File drag-and-drop support
- Analytics dashboard access from chat header
- Dark/Light theme toggle
- Booking modal with room selection
- **4 Payment method options** with dynamic instructions

### Security Features
- Rate limiting (30 requests/minute)
- Input sanitization
- SQL injection prevention
- Non-root Docker deployment

---

## Project Structure

```
sarova-hotel-chatbot/
├── data/
│   ├── Sarova-Hotel.txt       # Hotel information text
│   ├── pdf_text.txt           # Extracted PDF content
│   ├── website_text.txt       # Scraped website content
│   ├── keywords.txt           # Extracted keywords
│   ├── bookings.json          # Booking records
│   ├── transactions.json       # Payment transaction records
│   └── analytics.json         # Conversation analytics
├── scripts/
│   ├── 01_02_extract_pdf.py   # PDF text extraction
│   ├── 01_03_scrape_website.py # Website scraping
│   ├── 02_01_extract_keywords.py # Keyword extraction
│   ├── 02_02_chatbot_cli.py   # CLI chatbot interface
│   ├── 02_03_flask_app.py     # Flask web application
│   ├── notifications.py       # WhatsApp/SMS notifications (Twilio)
│   ├── analytics.py           # Conversation analytics service
│   ├── translations.py        # Multi-language support
│   ├── booking.py             # Booking system
│   └── payments.py            # Payment processing (M-Pesa, Stripe, PayPal)
├── templates/
│   ├── index.html             # Chat interface
│   └── analytics.html         # Analytics dashboard
├── .streamlit/
│   └── app.py                 # Streamlit demo app
├── tests/
│   └── test_chatbot.py        # Unit tests
├── .github/
│   └── workflows/              # CI/CD pipelines
├── Dockerfile                  # Multi-stage Docker build
├── docker-compose.yml          # Docker Compose config
├── requirements.txt            # Python dependencies
├── render.yaml                 # Render deployment config
├── railway.json                # Railway deployment config
├── fly.toml                    # Fly.io deployment config
├── DEPLOYMENT.md               # Deployment guide
└── README.md                   # This file
```

---

## Quick Start

### Prerequisites

- Python 3.9 or higher
- OpenAI API key

### Local Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/OumaCavin/sarova-hotel-chatbot.git
   cd sarova-hotel-chatbot
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   ```bash
   export OPENAI_API_KEY=your_api_key_here
   ```

5. Run the application:
   ```bash
   python scripts/02_03_flask_app.py
   ```

6. Open your browser: `http://localhost:5000`

### Docker Deployment

```bash
# Build and run with Docker
docker build -t sarova-chatbot .
docker run -p 5000:5000 -e OPENAI_API_KEY=your_key sarova-chatbot

# Or with Docker Compose
docker-compose up -d
```

---

## Usage

### Web Interface

The web interface provides a modern, responsive chat experience with:

- Real-time message display
- Typing indicators
- Quick action buttons for common questions
- Professional hotel branding
- Connection status indicator
- File upload support

### CLI Interface

For testing or terminal-based interaction:

```bash
python scripts/02_02_chatbot_cli.py
```

### Data Preparation Scripts

```bash
# Extract PDF content
python scripts/01_02_extract_pdf.py

# Scrape website
python scripts/01_03_scrape_website.py

# Extract keywords
python scripts/02_01_extract_keywords.py
```

---

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | Your OpenAI API key | Yes |
| `SECRET_KEY` | Flask secret key | No (auto-generated) |
| `FLASK_DEBUG` | Enable Flask debug mode | No |
| `PORT` | Server port (default: 5000) | No |
| `TWILIO_ACCOUNT_SID` | Twilio Account SID for WhatsApp/SMS | No |
| `TWILIO_AUTH_TOKEN` | Twilio Auth Token | No |
| `TWILIO_WHATSAPP_FROM` | Twilio WhatsApp number (e.g., whatsapp:+14155238886) | No |
| `TWILIO_SMS_FROM` | Twilio SMS number | No |
| `HOTEL_PHONE` | Hotel contact number (default: +254 708 101 604) | No |
| `MPESA_API_KEY` | Safaricom Daraja API key | No |
| `MPESA_SHORTCODE` | M-Pesa shortcode (default: 174379) | No |
| `MPESA_PASSKEY` | M-Pesa passkey | No |
| `MPESA_CALLBACK_URL` | M-Pesa callback URL | No |
| `STRIPE_API_KEY` | Stripe API key | No |
| `PAYPAL_CLIENT_ID` | PayPal client ID | No |
| `PAYPAL_CLIENT_SECRET` | PayPal client secret | No |
| `PAYPAL_MODE` | PayPal mode: sandbox or live (default: sandbox) | No |

### Analytics Dashboard

Access conversation insights at `/analytics`:
- Total conversations and messages
- Sentiment breakdown
- Language distribution
- Top queries
- Daily trends (last 7 days)

### Demo Mode Toggle

The chat interface and analytics dashboard include a **mode toggle** to switch between:

| Mode | Description |
|------|-------------|
| **Demo** | Uses mock responses and sample data - no backend required |
| **Live** | Connects to your deployed backend for real AI-powered responses |

#### Configuration

To enable Live mode, set the `LIVE_BACKEND_URL` variable in the HTML files:

1. Open `demo/chat.html` or `demo/analytics.html`
2. Find this line:
   ```javascript
   const LIVE_BACKEND_URL = ''; // Set your deployed backend URL here
   ```
3. Replace with your deployed URL:
   ```javascript
   const LIVE_BACKEND_URL = 'https://sarova-chatbot.onrender.com';
   ```

#### Live Mode Requirements

For Live mode to work, you need:
1. Deploy the Flask app to a hosting platform (Render, Railway, Fly.io)
2. Set the `OPENAI_API_KEY` environment variable
3. Configure the `LIVE_BACKEND_URL` in the demo HTML files

### Booking System API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/rooms` | GET | Get available room types |
| `/api/availability` | POST | Check room availability |
| `/api/bookings` | POST | Create a new booking |
| `/api/bookings/<id>` | GET | Get booking details |
| `/api/bookings/<id>/cancel` | POST | Cancel a booking |
| `/api/bookings/instant` | POST | Instant booking with payment |

### Payment System API

The payment system supports 4 payment methods for seamless hotel bookings:

| Payment Method | Description | Currency |
|---------------|-------------|----------|
| **M-Pesa** | Safaricom mobile money (Kenya) | KES |
| **Credit Card** | Visa, Mastercard, Amex | USD, EUR, GBP |
| **PayPal** | PayPal account payments | USD, EUR, GBP |
| **Bank Transfer** | Direct bank transfer (Equity Bank) | USD, EUR, GBP, KES |

#### Payment API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/payments/methods` | GET | List all available payment methods |
| `/api/payments/initiate` | POST | Initiate a payment for a booking |
| `/api/payments/mpesa/status` | POST | Check M-Pesa STK push status |
| `/api/payments/paypal/execute` | POST | Execute/complete PayPal payment |
| `/api/payments/transaction/<id>` | GET | Get transaction details |
| `/api/payments/booking/<id>` | GET | Get payment for a booking |
| `/api/payments/refund` | POST | Process a refund |

#### Example: Initiate Payment

```bash
# Initiate M-Pesa payment
curl -X POST https://your-domain.com/api/payments/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "booking_id": "BK123456",
    "amount": 15000,
    "payment_method": "mpesa",
    "payment_details": {
      "phone": "254712345678"
    },
    "customer_info": {
      "name": "John Doe",
      "email": "john@example.com"
    }
  }'
```

#### Example: Credit Card Payment

```bash
curl -X POST https://your-domain.com/api/payments/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "booking_id": "BK123456",
    "amount": 150,
    "payment_method": "credit_card",
    "payment_details": {
      "number": "4111111111111111",
      "expiry": "12/25",
      "cvv": "123"
    },
    "customer_info": {
      "name": "John Doe",
      "email": "john@example.com"
    }
  }'
```

#### Example: Bank Transfer

```bash
curl -X POST https://your-domain.com/api/payments/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "booking_id": "BK123456",
    "amount": 150,
    "payment_method": "bank_transfer",
    "payment_details": {},
    "customer_info": {
      "name": "John Doe",
      "email": "john@example.com"
    }
  }'
```

#### Payment Response Format

```json
{
  "success": true,
  "transaction_id": "TXN17437920240101120000ABC123",
  "message": "Payment request sent to 254712345678. Please check your phone and enter your PIN.",
  "instructions": {
    "step1": "Check your phone for the M-Pesa prompt",
    "step2": "Enter your M-Pesa PIN",
    "step3": "Confirm payment amount",
    "step4": "Wait for confirmation SMS"
  }
}
```

---

## Kenyan Hospitality Theme

The chatbot embodies Kenyan hospitality with:

- Warm, welcoming greetings ("Karibu" - Welcome)
- Information about local attractions
- Authentic Kenyan cuisine references
- Safari and adventure package information
- Local contact details and services
- Swahili language support ("Jambo!", "Karibu!", "Asante!")

---

## Deployment Platforms

| Platform | Status | Docs |
|----------|--------|------|
| Render.com | Ready | [Guide](DEPLOYMENT.md#1-rendercom-recommended) |
| Railway.app | Ready | [Guide](DEPLOYMENT.md#2-railwayapp) |
| Fly.io | Ready | [Guide](DEPLOYMENT.md#3-flyio) |
| Hugging Face | Ready | [Guide](DEPLOYMENT.md#4-hugging-face-spaces) |
| Docker | Ready | [Guide](DEPLOYMENT.md#6-docker--any-cloud-provider) |

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed deployment instructions.

---

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=scripts --cov-report=html

# View coverage report
open htmlcov/index.html
```

---

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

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