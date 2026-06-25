"""
Flask Web Application for Hotel Chatbot
Author: Cavin Otieno
Description: Production-ready web-based chatbot interface for Sarova Hilltop Hotel.
Features: Rate limiting, input sanitization, conversation history, sentiment analysis, logging.
"""

import os
import re
import json
import logging
from datetime import datetime, timedelta
from functools import wraps
from collections import defaultdict
from flask import Flask, render_template, request, jsonify, session
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from langchain_openai import OpenAI
from langchain.prompts import PromptTemplate

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(32))

# Initialize rate limiter
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["100 per minute", "500 per hour"],
    storage_uri="memory://"
)

# Initialize OpenAI client
llm = OpenAI(
    model="gpt-3.5-turbo-instruct",
    temperature=0,
    openai_api_key=os.environ.get("OPENAI_API_KEY")
)


def sanitize_input(text):
    """Sanitize user input to prevent injection attacks."""
    if not text:
        return ""

    # Remove null bytes
    text = text.replace('\x00', '')

    # Trim whitespace
    text = text.strip()

    # Limit length to 2000 characters
    text = text[:2000]

    # Remove potential HTML/script tags
    text = re.sub(r'<[^>]*>', '', text)

    # Remove potential SQL injection patterns
    sql_patterns = ['DROP TABLE', 'DELETE FROM', 'INSERT INTO', 'UPDATE ', 'SELECT ', '--', ';--', '/*', '*/', 'xp_', 'sp_']
    for pattern in sql_patterns:
        text = re.sub(re.escape(pattern), '', text, flags=re.IGNORECASE)

    return text


def analyze_sentiment(text):
    """Analyze the sentiment of user input and detect escalation triggers."""
    text_lower = text.lower()

    # Escalation triggers - words that suggest frustration, urgency, or complaints
    escalation_keywords = [
        'angry', 'frustrated', 'terrible', 'horrible', 'worst', 'awful',
        'complaint', 'manager', 'supervisor', 'escalate', 'lawsuit',
        ' refund', 'cancel', 'demand', 'emergency', 'urgent', 'immediately'
    ]

    # Negative sentiment indicators
    negative_keywords = [
        'bad', 'poor', 'disappointed', 'unhappy', 'upset', 'problem',
        'issue', 'wrong', 'broken', 'slow', 'rude', 'dirty', 'cold'
    ]

    # Positive sentiment indicators
    positive_keywords = [
        'thank', 'great', 'excellent', 'amazing', 'wonderful', 'perfect',
        'love', 'helpful', 'friendly', 'recommend', 'best', 'beautiful'
    ]

    sentiment_score = 0

    # Check for escalation triggers
    for keyword in escalation_keywords:
        if keyword in text_lower:
            return 'escalate', 1.0

    # Check for negative sentiment
    for keyword in negative_keywords:
        if keyword in text_lower:
            sentiment_score -= 0.3

    # Check for positive sentiment
    for keyword in positive_keywords:
        if keyword in text_lower:
            sentiment_score += 0.3

    if sentiment_score < -0.5:
        return 'negative', abs(sentiment_score)
    elif sentiment_score > 0.5:
        return 'positive', abs(sentiment_score)
    else:
        return 'neutral', abs(sentiment_score)


def detect_language(text):
    """Detect if input is in a language other than English."""
    # Simple heuristic: check for non-ASCII characters common in other languages
    swahili_common = ['jambo', 'karibu', 'asante', 'habari', 'kwaheri', 'mambo']
    text_lower = text.lower()

    for word in swahili_common:
        if word in text_lower:
            return 'swahili'

    return 'en'


def init_conversation_history():
    """Initialize conversation history in session."""
    if 'conversation_history' not in session:
        session['conversation_history'] = []


def add_to_history(role, content, sentiment=None):
    """Add a message to conversation history."""
    init_conversation_history()

    entry = {
        'role': role,
        'content': content,
        'timestamp': datetime.now().isoformat()
    }

    if sentiment:
        entry['sentiment'] = sentiment

    # Keep only last 10 messages
    history = session['conversation_history']
    history.append(entry)

    if len(history) > 10:
        history = history[-10:]

    session['conversation_history'] = history


def build_contextual_prompt(question, conversation_history):
    """Build a prompt with conversation context."""
    context = load_context()

    # Add conversation history context
    history_context = ""
    if conversation_history:
        history_context = "\n\nPrevious conversation:\n"
        for entry in conversation_history[-5:]:
            role = "Guest" if entry['role'] == 'user' else "Sam"
            history_context += f"{role}: {entry['content']}\n"

    template = context + history_context + """

You are the hotel concierge of Sarova Hilltop Hotel, Nairobi, Kenya. Your name is "Sam" and you are warm, professional, and knowledgeable about all aspects of the hotel and Nairobi area.

Your expertise is exclusively in providing information and assistance related to:
- Sarova Hilltop Hotel accommodations, services, and facilities
- Hotel dining options and cuisine
- Local attractions and activities in Nairobi
- Booking inquiries and special requests
- General hotel policies and procedures

You do not provide information outside of this scope. If a question is not about Sarova Hilltop Hotel or our services, respond politely with: "I'm sorry, I'm specifically here to assist with anything related to Sarova Hilltop Hotel. For other inquiries, please contact our main reception at +254 20 123 4567."

Always be helpful, courteous, and provide accurate information about our hotel. If you're unsure about something, offer to connect the guest with the appropriate department.

Question: {question}

Answer:
"""
    return template


def load_context():
    """Load hotel context from text files."""
    context = ""

    # Load PDF text
    try:
        with open("data/pdf_text.txt", "r", encoding="utf-8") as file:
            context += file.read() + "\n\n"
    except FileNotFoundError:
        pass

    # Load website text
    try:
        with open("data/website_text.txt", "r", encoding="utf-8") as file:
            context += file.read() + "\n\n"
    except FileNotFoundError:
        pass

    # Load base hotel info
    try:
        with open("data/Sarova-Hotel.txt", "r", encoding="utf-8") as file:
            context += file.read()
    except FileNotFoundError:
        pass

    return context if context else "Sarova Hilltop Hotel - Nairobi, Kenya"


def query_llm(question, conversation_history=None):
    """Send a query to the LLM with conversation context."""
    template = build_contextual_prompt(question, conversation_history)

    prompt = PromptTemplate(
        input_variables=["question"],
        template=template
    )

    chain = prompt | llm
    response = chain.invoke({"question": question})

    return response


@app.route("/")
def index():
    """Render the main chat interface."""
    init_conversation_history()
    return render_template("index.html")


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
        history = session.get('conversation_history', [])

        # Analyze sentiment
        sentiment, confidence = analyze_sentiment(question)
        language = detect_language(question)

        logger.info(f"User query - Sentiment: {sentiment}, Language: {language}, Question: {question[:100]}")

        # Add user message to history
        add_to_history('user', question, sentiment)

        # Query the LLM
        response = query_llm(question, history)

        # Add bot response to history
        add_to_history('assistant', response)

        # Check for escalation
        escalation_response = None
        if sentiment == 'escalate':
            escalation_response = "I understand your concern. Let me connect you with our guest relations manager. Please call +254 20 123 4567 or stay on the line."
            logger.warning(f"Escalation triggered - Question: {question[:100]}")

        return jsonify({
            "response": response,
            "sentiment": sentiment,
            "language": language,
            "escalation": escalation_response is not None,
            "escalationMessage": escalation_response,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Error in chatbot endpoint: {str(e)}")
        return jsonify({"error": "An error occurred. Please try again."}), 500


@app.route("/history", methods=["GET"])
def get_history():
    """Get conversation history."""
    init_conversation_history()
    return jsonify({
        "history": session.get('conversation_history', []),
        "count": len(session.get('conversation_history', []))
    })


@app.route("/history/clear", methods=["POST"])
def clear_history():
    """Clear conversation history."""
    session['conversation_history'] = []
    return jsonify({"status": "cleared"})


@app.route("/upload", methods=["POST"])
def handle_upload():
    """Handle file uploads for booking inquiries."""
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400

        # Allowed file extensions
        allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx'}

        def allowed_file(filename):
            return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

        if not allowed_file(file.filename):
            return jsonify({"error": "File type not allowed"}), 400

        # Check file size (max 5MB)
        file.seek(0, 2)
        size = file.tell()
        file.seek(0)

        if size > 5 * 1024 * 1024:
            return jsonify({"error": "File too large. Maximum size is 5MB."}), 400

        # Save file
        upload_dir = "uploads"
        os.makedirs(upload_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{sanitize_input(file.filename)}"
        filepath = os.path.join(upload_dir, filename)

        file.save(filepath)

        logger.info(f"File uploaded: {filename}")

        return jsonify({
            "status": "success",
            "filename": filename,
            "message": "File received. Our team will review and contact you shortly."
        })

    except Exception as e:
        logger.error(f"Error handling upload: {str(e)}")
        return jsonify({"error": "Error uploading file"}), 500


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint with detailed status."""
    try:
        # Check OpenAI connection
        openai_status = "configured" if os.environ.get("OPENAI_API_KEY") else "missing"

        # Check context files
        context_files = {
            "pdf_text.txt": os.path.exists("data/pdf_text.txt"),
            "website_text.txt": os.path.exists("data/website_text.txt"),
            "Sarova-Hotel.txt": os.path.exists("data/Sarova-Hotel.txt")
        }

        return jsonify({
            "status": "healthy",
            "hotel": "Sarova Hilltop Hotel",
            "timestamp": datetime.now().isoformat(),
            "services": {
                "openai": openai_status,
                "rate_limiting": "enabled"
            },
            "context_files": context_files
        })
    except Exception as e:
        logger.error(f"Health check error: {str(e)}")
        return jsonify({"status": "unhealthy", "error": str(e)}), 500


@app.errorhandler(429)
def ratelimit_handler(e):
    """Handle rate limit exceeded."""
    logger.warning(f"Rate limit exceeded from {get_remote_address()}")
    return jsonify({
        "error": "Too many requests. Please wait a moment before trying again.",
        "retry_after": 60
    }), 429


@app.errorhandler(500)
def internal_error(e):
    """Handle internal server errors."""
    logger.error(f"Internal server error: {str(e)}")
    return jsonify({"error": "An internal error occurred. Please try again later."}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "False").lower() == "true"

    logger.info(f"Starting Sarova Hotel Chatbot on port {port}")
    app.run(host="0.0.0.0", port=port, debug=debug)
