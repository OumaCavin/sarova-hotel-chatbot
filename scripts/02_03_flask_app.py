"""
Flask Web Application for Hotel Chatbot
Author: Cavin Otieno
Description: Production-ready web-based chatbot interface for Sarova Hilltop Hotel.
Features: Rate limiting, input sanitization, conversation history, sentiment analysis, logging,
          WhatsApp notifications, analytics, multi-language support, booking system.
"""

import json
import logging
import os
import re
import sys
from pathlib import Path

# Add project root to Python path for module imports
_project_root = Path(__file__).resolve().parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from collections import defaultdict
from datetime import datetime, timedelta
from functools import wraps

from flask import Flask, jsonify, render_template, request, session
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

from scripts.analytics import get_analytics_service
from scripts.booking import get_booking_service
from scripts.database import (
    get_analytics_summary,
    get_conversation_history,
    init_database,
    save_analytics,
    save_conversation,
)

# Import new services
from scripts.notifications import get_notification_service
from scripts.payments import PaymentMethod, get_payment_service
from scripts.translations import detect_language, get_multilingual_response

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# The module lives in scripts/, so the template and static folders have to be
# pointed at the project root explicitly. Without this Flask would look for
# scripts/templates and every page would fail with TemplateNotFound.
app = Flask(
    __name__,
    template_folder=str(_project_root / "templates"),
    static_folder=str(_project_root / "static"),
)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(32))

# Initialize rate limiter
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["100 per minute", "500 per hour"],
    storage_uri=os.environ.get("RATE_LIMIT_STORAGE_URI", "memory://"),
)

# LLM configuration. The client is created lazily so the application still
# boots and answers from the local knowledge base when no API key is set.
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-3.5-turbo")
_llm_client = None


def get_llm():
    """Return the configured chat model, or None when it is unavailable."""
    global _llm_client
    if _llm_client is None and OPENAI_API_KEY:
        try:
            _llm_client = ChatOpenAI(
                model=OPENAI_MODEL, temperature=0, openai_api_key=OPENAI_API_KEY
            )
            logger.info("LLM client initialized with model %s", OPENAI_MODEL)
        except Exception as exc:
            logger.error("Failed to initialize LLM client: %s", exc)
    return _llm_client


# Initialize services
notification_service = get_notification_service()
analytics_service = get_analytics_service()
booking_service = get_booking_service()
payment_service = get_payment_service()

# Initialize database
try:
    init_database()
    logger.info("Database initialized successfully")
except Exception as e:
    logger.warning(f"Database initialization skipped: {str(e)}")


def sanitize_input(text):
    """Sanitize user input to prevent injection attacks."""
    if not text:
        return ""

    # Remove null bytes
    text = text.replace("\x00", "")

    # Trim whitespace
    text = text.strip()

    # Limit length to 2000 characters
    text = text[:2000]

    # Remove script, style and embedded content blocks together with their
    # contents, so the inner text of an injected script cannot survive.
    text = re.sub(
        r"(?is)<(script|style|iframe|object|embed)[^>]*>.*?</\1\s*>", " ", text
    )

    # Remove any remaining HTML tags
    text = re.sub(r"<[^>]*>", "", text)

    # Remove potential SQL injection patterns
    sql_patterns = [
        "DROP TABLE",
        "DELETE FROM",
        "INSERT INTO",
        "UPDATE ",
        "SELECT ",
        "--",
        ";--",
        "/*",
        "*/",
        "xp_",
        "sp_",
    ]
    for pattern in sql_patterns:
        text = re.sub(re.escape(pattern), "", text, flags=re.IGNORECASE)

    return text


def analyze_sentiment(text):
    """Analyze the sentiment of user input and detect escalation triggers."""
    text_lower = text.lower()

    # Escalation triggers - words that suggest frustration, urgency, or complaints
    escalation_keywords = [
        "angry",
        "frustrated",
        "terrible",
        "horrible",
        "worst",
        "awful",
        "complaint",
        "manager",
        "supervisor",
        "escalate",
        "lawsuit",
        " refund",
        "cancel",
        "demand",
        "emergency",
        "urgent",
        "immediately",
    ]

    # Negative sentiment indicators
    negative_keywords = [
        "bad",
        "poor",
        "disappointed",
        "unhappy",
        "upset",
        "problem",
        "issue",
        "wrong",
        "broken",
        "slow",
        "rude",
        "dirty",
        "cold",
    ]

    # Positive sentiment indicators
    positive_keywords = [
        "thank",
        "great",
        "excellent",
        "amazing",
        "wonderful",
        "perfect",
        "love",
        "helpful",
        "friendly",
        "recommend",
        "best",
        "beautiful",
    ]

    sentiment_score = 0

    # Check for escalation triggers
    for keyword in escalation_keywords:
        if keyword in text_lower:
            return "escalate", 1.0

    # Check for negative sentiment
    for keyword in negative_keywords:
        if keyword in text_lower:
            sentiment_score -= 0.3

    # Check for positive sentiment
    for keyword in positive_keywords:
        if keyword in text_lower:
            sentiment_score += 0.3

    if sentiment_score < -0.5:
        return "negative", abs(sentiment_score)
    elif sentiment_score > 0.5:
        return "positive", abs(sentiment_score)
    else:
        return "neutral", abs(sentiment_score)


def init_conversation_history():
    """Initialize conversation history in session."""
    if "conversation_history" not in session:
        session["conversation_history"] = []

    # Initialize user ID if not exists
    if "user_id" not in session:
        session["user_id"] = f"user_{datetime.now().timestamp()}"


def add_to_history(role, content, sentiment=None):
    """Add a message to conversation history."""
    init_conversation_history()

    entry = {"role": role, "content": content, "timestamp": datetime.now().isoformat()}

    if sentiment:
        entry["sentiment"] = sentiment

    # Keep only last 10 messages
    history = session["conversation_history"]
    history.append(entry)

    if len(history) > 10:
        history = history[-10:]

    session["conversation_history"] = history


def build_contextual_prompt(question, conversation_history):
    """Build a prompt with conversation context."""
    context = escape_braces(load_context())

    # Add conversation history context
    history_context = ""
    if conversation_history:
        history_context = "\n\nPrevious conversation:\n"
        for entry in conversation_history[-5:]:
            role = "Guest" if entry["role"] == "user" else "Sam"
            history_context += f"{role}: {entry['content']}\n"
    history_context = escape_braces(history_context)

    template = context + history_context + """

You are the hotel concierge of Sarova Hilltop Hotel, Nairobi, Kenya. Your name is "Sam" and you are warm, professional, and knowledgeable about all aspects of the hotel and Nairobi area.

Your expertise is exclusively in providing information and assistance related to:
- Sarova Hilltop Hotel accommodations, services, and facilities
- Hotel dining options and cuisine
- Local attractions and activities in Nairobi
- Booking inquiries and special requests
- General hotel policies and procedures

You do not provide information outside of this scope. If a question is not about Sarova Hilltop Hotel or our services, respond politely with: "I'm sorry, I'm specifically here to assist with anything related to Sarova Hilltop Hotel. For other inquiries, please contact our main reception at +254 708 101 604."

Always be helpful, courteous, and provide accurate information about our hotel. If you're unsure about something, offer to connect the guest with the appropriate department.

Question: {question}

Answer:
"""
    return template


def data_path(filename):
    """Resolve a file inside the project data directory."""
    return _project_root / "data" / filename


def load_context():
    """Load hotel context from text files."""
    context = ""

    for filename in ("pdf_text.txt", "website_text.txt", "Sarova-Hotel.txt"):
        try:
            context += data_path(filename).read_text(encoding="utf-8") + "\n\n"
        except (FileNotFoundError, OSError):
            continue

    return context if context.strip() else "Sarova Hilltop Hotel - Nairobi, Kenya"


# Common English words excluded from keyword matching.
_STOP_WORDS = {
    "the",
    "and",
    "for",
    "are",
    "but",
    "not",
    "you",
    "all",
    "can",
    "her",
    "was",
    "one",
    "our",
    "out",
    "has",
    "had",
    "his",
    "how",
    "its",
    "may",
    "did",
    "get",
    "any",
    "who",
    "would",
    "there",
    "their",
    "what",
    "about",
    "which",
    "when",
    "will",
    "with",
    "this",
    "that",
    "from",
    "have",
    "they",
    "been",
    "were",
    "please",
    "thank",
    "thanks",
    "hello",
    "tell",
    "know",
    "want",
    "need",
    "hotel",
    "sarova",
    "hilltop",
}


def escape_braces(text):
    """Escape curly braces so prompt templates only interpret {question}."""
    return text.replace("{", "{{").replace("}", "}}")


def tokenize(text):
    """Split text into lowercase content tokens."""
    return {
        word
        for word in re.findall(r"[a-z0-9']+", text.lower())
        if len(word) > 2 and word not in _STOP_WORDS
    }


# Guest vocabulary that maps onto the knowledge base headings, so a question
# about "rooms" reaches the accommodation section.
HEADING_SYNONYMS = {
    "accommodations": {"room", "rooms", "suite", "suites", "bed", "bedroom", "stay"},
    "dining": {
        "restaurant",
        "restaurants",
        "food",
        "eat",
        "meal",
        "cuisine",
        "dinner",
        "lunch",
        "breakfast",
        "drinks",
        "bar",
        "cafe",
    },
    "facilities and services": {
        "facility",
        "facilities",
        "amenities",
        "amenity",
        "service",
        "services",
        "gym",
        "pool",
        "spa",
        "wifi",
        "internet",
        "conference",
    },
    "local attractions": {
        "near",
        "nearby",
        "attraction",
        "attractions",
        "tour",
        "tours",
        "museum",
        "park",
        "visit",
        "around",
        "shopping",
        "excursion",
    },
    "special packages": {
        "package",
        "packages",
        "safari",
        "offer",
        "offers",
        "promotion",
        "deal",
        "honeymoon",
        "business",
    },
    "contact information": {
        "contact",
        "phone",
        "email",
        "address",
        "reach",
        "call",
        "directions",
        "check",
        "checkout",
        "time",
    },
    "guest reviews": {"review", "reviews", "feedback", "testimonials"},
}


def split_sections(context):
    """Split the knowledge base into titled sections.

    Headings are the short upper-case lines such as "ACCOMMODATIONS" or
    "DINING". Text before the first heading is returned as a preamble.
    """
    sections = []
    heading = ""
    body = []

    for line in context.split("\n"):
        stripped = line.strip()
        is_heading = (
            stripped
            and len(stripped) <= 40
            and stripped.isupper()
            and not stripped.startswith("-")
            and any(char.isalpha() for char in stripped)
        )
        if is_heading:
            if heading or body:
                sections.append((heading, "\n".join(body).strip()))
            heading = stripped
            body = []
        else:
            body.append(line)

    if heading or body:
        sections.append((heading, "\n".join(body).strip()))

    return [section for section in sections if section[0] or section[1]]


def retrieve_context(question, top_k=1):
    """Return the knowledge-base sections most relevant to the question.

    A heading match weighs more than a body match, so a question about rooms
    returns the accommodation section rather than an unrelated list of
    facilities.
    """
    sections = split_sections(load_context())
    if not sections:
        return ""

    question_tokens = tokenize(question)
    if not question_tokens:
        return sections[0][1]

    scored = []
    for heading, body in sections:
        heading_tokens = tokenize(heading) | HEADING_SYNONYMS.get(
            heading.strip().lower(), set()
        )
        body_tokens = tokenize(body)
        if not body_tokens:
            continue

        heading_overlap = question_tokens & heading_tokens
        body_overlap = question_tokens & body_tokens
        if not heading_overlap and not body_overlap:
            continue

        score = 3.0 * len(heading_overlap) + len(body_overlap) / (
            len(question_tokens) ** 0.5 * len(body_tokens) ** 0.5
        )
        scored.append((score, heading, body))

    if not scored:
        return ""

    scored.sort(key=lambda item: item[0], reverse=True)

    passages = []
    for _score, heading, body in scored[:top_k]:
        passages.append("%s\n%s" % (heading, body) if heading else body)

    return "\n\n".join(passage for passage in passages if passage)


def build_offline_response(question):
    """Compose a concierge answer from the local hotel knowledge base."""
    passages = retrieve_context(question)

    if passages:
        return (
            "Welcome to Sarova Hilltop Hotel. Here is what I can tell you:\n\n"
            f"{passages}\n\n"
            "For anything further, our reception is available on +254 708 101 604 "
            "or reservations@sarovahilltop.com."
        )

    return (
        "I do not have that specific detail in my hotel notes just yet. "
        "Our reception team on +254 708 101 604 will be glad to help, and I "
        "can also arrange a dining recommendation, an airport transfer, or a "
        "day trip to Nairobi National Park."
    )


def query_llm(question, conversation_history=None):
    """Answer a question using the LLM when one is configured, and the local
    hotel knowledge base otherwise."""
    client = get_llm()
    if client is None:
        logger.info("No LLM client configured, answering from knowledge base")
        return build_offline_response(question)

    template = build_contextual_prompt(question, conversation_history)

    try:
        prompt = PromptTemplate(input_variables=["question"], template=template)
        chain = prompt | client
        return chain.invoke({"question": question})
    except Exception as exc:
        logger.warning("LLM request failed, using knowledge base fallback: %s", exc)
        return build_offline_response(question)


@app.route("/")
def index():
    """Render the main chat interface."""
    init_conversation_history()
    return render_template("index.html")


@app.route("/analytics")
def analytics():
    """Render the analytics dashboard."""
    return render_template("analytics.html")


@app.route("/analytics/data")
def analytics_data():
    """Get analytics dashboard data."""
    data = analytics_service.get_dashboard_data()
    return jsonify(data)


@app.route("/chatbot", methods=["POST"])
@limiter.limit("30 per minute")
def chatbot():
    """Handle chatbot API requests with rate limiting and sanitization."""
    try:
        data = request.get_json()
        question = data.get("question", "")

        # Sanitize input
        question = sanitize_input(question)

        if not question:
            logger.warning("Empty question received")
            return jsonify({"error": "Please enter a question"}), 400

        # Initialize conversation history
        init_conversation_history()
        history = session.get("conversation_history", [])
        user_id = session.get("user_id", "anonymous")

        # Analyze sentiment
        sentiment, confidence = analyze_sentiment(question)

        # Detect language
        language = detect_language(question)

        logger.info(
            f"User query - Sentiment: {sentiment}, Language: {language}, Question: {question[:100]}"
        )

        # Add user message to history
        add_to_history("user", question, sentiment)

        # Save user message to database
        session_id = session.get("user_id", "anonymous")
        try:
            save_conversation(
                session_id, user_id, "user", question, sentiment, language
            )
        except Exception as e:
            logger.warning(f"Failed to save user message to database: {str(e)}")

        # Query the LLM
        response = query_llm(question, history)

        # Apply multilingual response if needed
        response = get_multilingual_response(question, language, response)

        # Add bot response to history
        add_to_history("assistant", response)

        # Save bot response to database
        try:
            save_conversation(
                session_id, user_id, "assistant", response, None, language
            )
        except Exception as e:
            logger.warning(f"Failed to save bot response to database: {str(e)}")

        # Track analytics
        analytics_service.track_message(
            user_id, question, response, sentiment, language
        )

        # Save analytics to database
        try:
            save_analytics(
                session_id, user_id, question, response, sentiment, language, 0
            )
        except Exception as e:
            logger.warning(f"Failed to save analytics to database: {str(e)}")

        # Check for escalation and send notification
        escalation_response = None
        if sentiment == "escalate":
            escalation_response = "I understand your concern. Let me connect you with our guest relations manager. Please call +254 20 123 4567 or stay on the line."
            logger.warning(f"Escalation triggered - Question: {question[:100]}")

            # Send WhatsApp alert to hotel
            notification_service.send_escalation_alert(
                guest_name="Guest",
                phone=data.get("phone", ""),
                issue_summary=question[:200],
            )

        return jsonify(
            {
                "response": response,
                "sentiment": sentiment,
                "language": language,
                "escalation": escalation_response is not None,
                "escalationMessage": escalation_response,
                "timestamp": datetime.now().isoformat(),
            }
        )

    except Exception as e:
        logger.error(f"Error in chatbot endpoint: {str(e)}")
        return jsonify({"error": "An error occurred. Please try again."}), 500


@app.route("/history", methods=["GET"])
def get_history():
    """Get conversation history."""
    init_conversation_history()
    return jsonify(
        {
            "history": session.get("conversation_history", []),
            "count": len(session.get("conversation_history", [])),
        }
    )


@app.route("/history/clear", methods=["POST"])
def clear_history():
    """Clear conversation history."""
    session["conversation_history"] = []
    return jsonify({"status": "cleared"})


@app.route("/upload", methods=["POST"])
def handle_upload():
    """Handle file uploads for booking inquiries."""
    try:
        if "file" not in request.files:
            return jsonify({"error": "No file provided"}), 400

        file = request.files["file"]

        if file.filename == "":
            return jsonify({"error": "No file selected"}), 400

        # Allowed file extensions
        allowed_extensions = {"png", "jpg", "jpeg", "gif", "pdf", "doc", "docx"}

        def allowed_file(filename):
            return (
                "." in filename
                and filename.rsplit(".", 1)[1].lower() in allowed_extensions
            )

        if not allowed_file(file.filename):
            return jsonify({"error": "File type not allowed"}), 400

        # Check file size (max 5MB)
        file.seek(0, 2)
        size = file.tell()
        file.seek(0)

        if size > 5 * 1024 * 1024:
            return jsonify({"error": "File too large. Maximum size is 5MB."}), 400

        # Save file
        upload_dir = _project_root / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{sanitize_input(file.filename)}"
        filepath = upload_dir / filename

        file.save(str(filepath))

        logger.info(f"File uploaded: {filename}")

        return jsonify(
            {
                "status": "success",
                "filename": filename,
                "message": "File received. Our team will review and contact you shortly.",
            }
        )

    except Exception as e:
        logger.error(f"Error handling upload: {str(e)}")
        return jsonify({"error": "Error uploading file"}), 500


# ============ BOOKING SYSTEM ROUTES ============


@app.route("/api/rooms", methods=["GET"])
def get_rooms():
    """Get available room types."""
    rooms = booking_service.get_room_types()
    return jsonify({"rooms": rooms})


@app.route("/api/availability", methods=["POST"])
def check_availability():
    """Check room availability for given dates."""
    data = request.get_json()
    check_in = data.get("check_in")
    check_out = data.get("check_out")
    room_type = data.get("room_type")

    if not check_in or not check_out:
        return jsonify({"error": "Check-in and check-out dates are required"}), 400

    availability = booking_service.check_availability(check_in, check_out, room_type)
    return jsonify(availability)


@app.route("/api/bookings", methods=["POST"])
def create_booking():
    """Create a new booking."""
    data = request.get_json()

    result = booking_service.create_booking(data)

    if result["success"]:
        # Send confirmation notification
        booking = result["booking"]
        notification_service.send_booking_confirmation(
            guest_name=booking["guest_name"],
            phone=booking["phone"],
            check_in=booking["check_in"],
            check_out=booking["check_out"],
            room_type=booking["room_name"],
        )

        return jsonify(result), 201
    else:
        return jsonify(result), 400


@app.route("/api/bookings/<booking_id>", methods=["GET"])
def get_booking(booking_id):
    """Get booking details."""
    booking = booking_service.get_booking(booking_id)

    if booking:
        return jsonify({"booking": booking})
    else:
        return jsonify({"error": "Booking not found"}), 404


@app.route("/api/bookings/<booking_id>/cancel", methods=["POST"])
def cancel_booking(booking_id):
    """Cancel a booking."""
    data = request.get_json()
    email = data.get("email")

    if not email:
        return jsonify({"error": "Email is required"}), 400

    result = booking_service.cancel_booking(booking_id, email)

    if result["success"]:
        return jsonify(result)
    else:
        return jsonify(result), 400


@app.route("/api/bookings/instant", methods=["POST"])
def create_instant_booking():
    """Create an instant booking with immediate confirmation."""
    data = request.get_json()

    result = booking_service.create_instant_booking(data)

    if result["success"]:
        # Send confirmation notification
        booking = result["booking"]
        notification_service.send_booking_confirmation(
            guest_name=booking["guest_name"],
            phone=booking["phone"],
            check_in=booking["check_in"],
            check_out=booking["check_out"],
            room_type=booking["room_name"],
        )

        return jsonify(result), 201
    else:
        return jsonify(result), 400


@app.route("/api/rooms/available", methods=["GET"])
def get_available_rooms():
    """Get available rooms for API (for frontend modal)."""
    check_in = request.args.get("check_in")
    check_out = request.args.get("check_out")

    if not check_in or not check_out:
        return jsonify({"error": "check_in and check_out dates are required"}), 400

    result = booking_service.get_available_rooms_api(check_in, check_out)
    return jsonify(result)


# ============ PAYMENT SYSTEM ROUTES ============


@app.route("/api/payments/methods", methods=["GET"])
def get_payment_methods():
    """Get all available payment methods."""
    methods = payment_service.get_payment_methods()
    return jsonify({"payment_methods": methods})


@app.route("/api/payments/initiate", methods=["POST"])
def initiate_payment():
    """Initiate a payment for a booking."""
    data = request.get_json()

    booking_id = data.get("booking_id")
    amount = data.get("amount")
    payment_method = data.get("payment_method")
    payment_details = data.get("payment_details", {})
    customer_info = data.get("customer_info", {})

    if not all([booking_id, amount, payment_method]):
        return (
            jsonify(
                {"error": "Missing required fields: booking_id, amount, payment_method"}
            ),
            400,
        )

    # Validate payment method
    valid_methods = [m.value for m in PaymentMethod]
    if payment_method not in valid_methods:
        return (
            jsonify(
                {"error": f"Invalid payment method. Valid methods: {valid_methods}"}
            ),
            400,
        )

    result = payment_service.process_payment(
        booking_id=booking_id,
        amount=amount,
        payment_method=payment_method,
        payment_details=payment_details,
        customer_info=customer_info,
    )

    if result.get("success"):
        return jsonify(result), 200
    else:
        return jsonify(result), 400


@app.route("/api/payments/mpesa/status", methods=["POST"])
def check_mpesa_status():
    """Check M-Pesa payment status."""
    data = request.get_json()
    checkout_request_id = data.get("checkout_request_id")

    if not checkout_request_id:
        return jsonify({"error": "checkout_request_id is required"}), 400

    result = payment_service.check_mpesa_payment_status(checkout_request_id)
    return jsonify(result)


@app.route("/api/payments/paypal/execute", methods=["POST"])
def execute_paypal():
    """Execute/complete PayPal payment."""
    data = request.get_json()
    paypal_order_id = data.get("paypal_order_id")
    payer_id = data.get("payer_id")

    if not paypal_order_id or not payer_id:
        return jsonify({"error": "paypal_order_id and payer_id are required"}), 400

    result = payment_service.execute_paypal_payment(paypal_order_id, payer_id)
    return jsonify(result)


@app.route("/api/payments/transaction/<transaction_id>", methods=["GET"])
def get_transaction(transaction_id):
    """Get transaction details."""
    transaction = payment_service.get_transaction(transaction_id)

    if transaction:
        return jsonify({"transaction": transaction})
    else:
        return jsonify({"error": "Transaction not found"}), 404


@app.route("/api/payments/booking/<booking_id>", methods=["GET"])
def get_booking_transaction(booking_id):
    """Get transaction for a specific booking."""
    transaction = payment_service.get_transaction_by_booking(booking_id)

    if transaction:
        return jsonify({"transaction": transaction})
    else:
        return jsonify({"error": "No transaction found for this booking"}), 404


@app.route("/api/payments/refund", methods=["POST"])
def refund_payment():
    """Process a refund."""
    data = request.get_json()
    transaction_id = data.get("transaction_id")
    reason = data.get("reason", "")

    if not transaction_id:
        return jsonify({"error": "transaction_id is required"}), 400

    result = payment_service.refund_payment(transaction_id, reason)

    if result.get("success"):
        return jsonify(result), 200
    else:
        return jsonify(result), 400


@app.route("/api/payments/webhook/<provider>", methods=["POST"])
def payment_webhook(provider):
    """Receive a payment callback from a provider.

    Each provider confirms the signature of its own callback before the
    transaction is touched.
    """
    raw_body = request.get_data()

    headers = {key: value for key, value in request.headers.items()}
    result = payment_service.apply_payment_webhook(provider, headers, raw_body)

    if result.get("success"):
        return jsonify(result), 200

    return jsonify(result), 400


# ============ NOTIFICATION ROUTES ============


@app.route("/api/notifications/safari", methods=["POST"])
def safari_notification():
    """Send safari booking notification."""
    data = request.get_json()

    result = notification_service.send_safari_booking(
        guest_name=data.get("guest_name", "Guest"),
        phone=data.get("phone", ""),
        safari_package=data.get("safari_package", ""),
        date=data.get("date", ""),
        guests=data.get("guests", 1),
    )

    return jsonify(result)


@app.route("/api/notifications/concierge", methods=["POST"])
def concierge_notification():
    """Send concierge request notification."""
    data = request.get_json()

    result = notification_service.send_concierge_notification(
        guest_name=data.get("guest_name", "Guest"),
        phone=data.get("phone", ""),
        request_type=data.get("request_type", "General"),
        details=data.get("details", ""),
    )

    return jsonify(result)


# ============ HEALTH CHECK ============


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint with detailed status."""
    try:
        # Check OpenAI connection
        openai_status = "configured" if OPENAI_API_KEY else "missing"

        # Check context files
        context_files = {
            "pdf_text.txt": data_path("pdf_text.txt").exists(),
            "website_text.txt": data_path("website_text.txt").exists(),
            "Sarova-Hotel.txt": data_path("Sarova-Hotel.txt").exists(),
        }

        # Check notification service
        notification_status = "enabled" if notification_service.enabled else "disabled"

        return jsonify(
            {
                "status": "healthy",
                "hotel": "Sarova Hilltop Hotel",
                "timestamp": datetime.now().isoformat(),
                "services": {
                    "openai": openai_status,
                    "response_mode": (
                        "llm" if get_llm() is not None else "knowledge_base"
                    ),
                    "rate_limiting": "enabled",
                    "notifications": notification_status,
                    "analytics": "enabled",
                    "booking": "enabled",
                    "payments": "enabled",
                },
                "payment_methods": {
                    "mpesa": {"name": "M-Pesa", "status": "active"},
                    "credit_card": {"name": "Credit/Debit Card", "status": "active"},
                    "paypal": {"name": "PayPal", "status": "active"},
                    "bank_transfer": {"name": "Bank Transfer", "status": "active"},
                },
                "context_files": context_files,
            }
        )
    except Exception as e:
        logger.error(f"Health check error: {str(e)}")
        return jsonify({"status": "unhealthy", "error": str(e)}), 500


@app.errorhandler(429)
def ratelimit_handler(e):
    """Handle rate limit exceeded."""
    logger.warning(f"Rate limit exceeded from {get_remote_address()}")
    return (
        jsonify(
            {
                "error": "Too many requests. Please wait a moment before trying again.",
                "retry_after": 60,
            }
        ),
        429,
    )


@app.errorhandler(500)
def internal_error(e):
    """Handle internal server errors."""
    logger.error(f"Internal server error: {str(e)}")
    return (
        jsonify({"error": "An internal error occurred. Please try again later."}),
        500,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "False").lower() == "true"

    logger.info(f"Starting Sarova Hotel Chatbot on port {port}")
    app.run(host="0.0.0.0", port=port, debug=debug)
