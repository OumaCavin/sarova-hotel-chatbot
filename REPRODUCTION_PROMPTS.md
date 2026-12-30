# Comprehensive Reproduction Prompts for Sarova Hilltop Hotel Chatbot

This document contains the complete set of prompts that can be used to reproduce the entire Sarova Hilltop Hotel Chatbot project from scratch. Each prompt is designed to guide an LLM through a specific step of the implementation.

**Author:** OumaCavin
**Email:** cavin.otieno012@gmail.com
**GitHub:** https://github.com/OumaCavin/sarova-hotel-chatbot

---

## Table of Contents

1. [Project Setup and Git Configuration](#phase-1-project-setup-and-git-configuration)
2. [Data and Content Creation](#phase-2-data-and-content-creation)
3. [Python Scripts Creation](#phase-3-python-scripts-creation)
4. [HTML Template with Modern CSS](#phase-4-html-template-with-modern-css)
5. [Project Documentation](#phase-5-project-documentation)
6. [Git Operations](#phase-6-git-operations)

---

## Phase 1: Project Setup and Git Configuration

### Prompt 1: Initialize Project Directory and Git Repository

```
Create a new project directory at `/workspace/sarova-hotel-chatbot` and initialize it with Git.

Configure Git with the following settings:
- Username: "OumaCavin"
- Email: "cavin.otieno012@gmail.com"

Create the following directory structure:
- `data/` - for hotel information and extracted content
- `scripts/` - for Python scripts
- `templates/` - for HTML templates

Then commit with the message: "chore: initialize project structure and git configuration"
```

### Prompt 2: Create Gitignore File

```
Create a `.gitignore` file in `/workspace/sarova-hotel-chatbot` with the following content:

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
.env

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# Testing
.pytest_cache/
.coverage
htmlcov/

# Build
dist/
build/
*.egg-info/

# OS
.DS_Store
Thumbs.db

# Project specific
data/pdf_text.txt
data/website_text.txt
data/keywords.txt
*.pdf

# Logs
*.log

Commit with the message: "chore: add gitignore for Python project"
```

### Prompt 3: Create Environment Template

```
Create a `.env.example` file in `/workspace/sarova-hotel-chatbot` with the following content:

# OpenAI API Key - Get your key at https://platform.openai.com/api-keys
OPENAI_API_KEY=your_openai_api_key_here

# Flask Configuration
FLASK_DEBUG=False
PORT=5000

Commit with the message: "feat: add environment variables template"
```

---

## Phase 2: Data and Content Creation

### Prompt 4: Create Kenyan Hotel Data File

```
Create a file named `data/Sarova-Hotel.txt` in `/workspace/sarova-hotel-chatbot` with the following content:

SAROVA HILLTOP HOTEL - NAIROBI
Welcome to Sarova Hilltop Hotel, your premier destination for luxury accommodation in the heart of Nairobi, Kenya. Nestled in the upscale Westlands district, our hotel offers stunning views of the Nairobi skyline and easy access to business districts, shopping centers, and cultural attractions.

ACCOMMODATIONS
Our hotel features 120 elegantly designed rooms and suites, each equipped with modern amenities to ensure your comfort:
- Deluxe Rooms with city views
- Executive Suites with separate living areas
- Presidential Suite for ultimate luxury
- All rooms include complimentary Wi-Fi, air conditioning, flat-screen TVs, and 24-hour room service

DINING
Experience culinary excellence at our award-winning restaurants:
- The Panorama Restaurant - International cuisine with panoramic city views
- Tastes of Kenya - Authentic Kenyan dishes featuring local ingredients
- The Coffee Lounge - Premium Kenyan coffee and light snacks
- The Rooftop Bar - Cocktails and beverages with sunset views

FACILITIES AND SERVICES
- Full-service spa and wellness center
- State-of-the-art fitness center
- Outdoor swimming pool with heated jacuzzi
- Business center with conference rooms
- Airport shuttle service (Jomo Kenyatta International Airport)
- Car rental and tour arrangement services
- 24-hour concierge desk
- On-site parking with valet service

LOCAL ATTRACTIONS
We are conveniently located near:
- Nairobi National Museum - 3 km
- Kenyatta International Conference Centre - 4 km
- Village Market Shopping Mall - 2 km
- Nairobi National Park - 15 km
- Giraffe Centre - 8 km
- Karen Blixen Museum - 6 km

SPECIAL PACKAGES
- Honeymoon packages with romantic dinner setups
- Business traveler packages with airport transfers
- Safari adventure packages including Amboseli and Maasai Mara tours
- Weekend getaway specials
- Corporate rates for long-stay guests

GUEST REVIEWS
"Our stay at Sarova Hilltop was exceptional. The staff went above and beyond to make our anniversary special." - Margaret K., Nairobi
"The rooftop restaurant offers the best views in Nairobi. Amazing food and service!" - David M., Mombasa

CONTACT INFORMATION
Address: Hilltop Road, Westlands, Nairobi, Kenya
Phone: +254 20 123 4567
Email: reservations@sarovahilltop.com
Website: www.sarovahilltop.com

Check-in time: 14:00 (2:00 PM)
Check-out time: 12:00 (12:00 PM)

Commit with the message: "feat: add Sarova Hilltop Hotel information data"
```

---

## Phase 3: Python Scripts Creation

### Prompt 5: Create PDF Extraction Script

```
Create a Python script at `scripts/01_02_extract_pdf.py` in `/workspace/sarova-hotel-chatbot` with the following content:

"""
PDF Text Extraction Script
Description: Extracts text content from a PDF file for use in the chatbot context.
"""

import fitz


def extract_text_from_pdf(pdf_file_path):
    """
    Extract all text content from a PDF file.

    Args:
        pdf_file_path: Path to the PDF file

    Returns:
        Extracted text content or error message
    """
    try:
        doc = fitz.open(pdf_file_path)
        pdf_text = ""
        for page_num in range(doc.page_count):
            page = doc.load_page(page_num)
            pdf_text += page.get_text("text")
        doc.close()
        return pdf_text
    except Exception as e:
        return f"Error extracting text: {e}"


if __name__ == "__main__":
    pdf_path = "data/Sarova-Hotel.pdf"
    extracted_text = extract_text_from_pdf(pdf_path)

    with open("data/pdf_text.txt", "w", encoding="utf-8") as file:
        file.write(extracted_text)

    print(f"Text extracted and saved to data/pdf_text.txt")

Commit with the message: "feat: add PDF text extraction script"
```

### Prompt 6: Create Website Scraping Script

```
Create a Python script at `scripts/01_03_scrape_website.py` in `/workspace/sarova-hotel-chatbot` with the following content:

"""
Website Scraping Script
Description: Scrapes text content from a hotel website for chatbot context.
"""

import requests
from bs4 import BeautifulSoup

target_url = "https://www.sarovahilltop.com"


def scrape_website(url):
    """
    Scrape text content from a website.

    Args:
        url: Target website URL

    Returns:
        Extracted text content or error message
    """
    try:
        response = requests.get(url, timeout=30)

        if response.status_code == 200:
            soup = BeautifulSoup(response.content, "html.parser")
            text = ""

            # Extract text from paragraphs
            for paragraph in soup.find_all("p"):
                text += paragraph.get_text() + "\n"

            # Also extract from headings for context
            for heading in soup.find_all(["h1", "h2", "h3", "h4"]):
                text += heading.get_text() + "\n"

            # Extract from list items
            for li in soup.find_all("li"):
                text += li.get_text() + "\n"

            return text.strip()
        else:
            return f"Error: Failed to retrieve website content. Status code: {response.status_code}"
    except requests.exceptions.RequestException as e:
        return f"Error: {e}"


if __name__ == "__main__":
    extracted_text = scrape_website(target_url)

    with open("data/website_text.txt", "w", encoding="utf-8") as text_file:
        text_file.write(extracted_text)

    print("Text extracted and saved to data/website_text.txt")

Commit with the message: "feat: add website scraping script"
```

### Prompt 7: Create Keyword Extraction Script

```
Create a Python script at `scripts/02_01_extract_keywords.py` in `/workspace/sarova-hotel-chatbot` with the following content:

"""
Keyword Extraction Script
Description: Uses OpenAI to extract keywords from provided text for context building.
"""

import os
from openai import OpenAI

# Initialize OpenAI client with environment variable
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))


def extract_keywords(text, max_keywords=20):
    """
    Extract keywords from text using OpenAI.

    Args:
        text: Input text to extract keywords from
        max_keywords: Maximum number of keywords to extract

    Returns:
        Extracted keywords as a string
    """
    prompt = f"""Extract the most important keywords from the following text.
    Return only a comma-separated list of {max_keywords} keywords or less.

    Text:
    {text}

    Keywords:"""

    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "You are a keyword extraction assistant. Return only keywords, separated by commas."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.5,
            max_tokens=200
        )

        return response.choices[0].message.content
    except Exception as e:
        return f"Error extracting keywords: {e}"


if __name__ == "__main__":
    # Read the hotel information text
    try:
        with open("data/Sarova-Hotel.txt", "r", encoding="utf-8") as file:
            hotel_text = file.read()

        keywords = extract_keywords(hotel_text)
        print("Extracted Keywords:")
        print(keywords)

        # Save keywords to file
        with open("data/keywords.txt", "w", encoding="utf-8") as file:
            file.write(keywords)

        print("\nKeywords saved to data/keywords.txt")
    except FileNotFoundError:
        print("Error: Please ensure data/Sarova-Hotel.txt exists")
    except Exception as e:
        print(f"Error: {e}")

Commit with the message: "feat: add keyword extraction script using OpenAI"
```

### Prompt 8: Create CLI Chatbot Script

```
Create a Python script at `scripts/02_02_chatbot_cli.py` in `/workspace/sarova-hotel-chatbot` with the following content:

"""
Hotel Chatbot - Command Line Interface
Description: Interactive CLI chatbot for Sarova Hilltop Hotel using LangChain and OpenAI.
"""

import os
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate

# Initialize OpenAI client
llm = ChatOpenAI(
    model=os.environ.get("OPENAI_MODEL", "gpt-3.5-turbo"),
    temperature=0,
    openai_api_key=os.environ.get("OPENAI_API_KEY")
)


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


# Create the prompt template
hotel_context = load_context()

hotel_assistant_template = hotel_context + """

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

hotel_assistant_prompt_template = PromptTemplate(
    input_variables=["question"],
    template=hotel_assistant_template
)

llm_chain = hotel_assistant_prompt_template | llm


def query_llm(question):
    """Send a query to the LLM and return the response."""
    response = llm_chain.invoke({"question": question})
    return response


def main():
    """Main CLI loop."""
    print("=" * 60)
    print("Sarova Hilltop Hotel - Virtual Concierge")
    print("Your premier destination in Nairobi, Kenya")
    print("=" * 60)
    print("\nWelcome! I'm Sam, your virtual concierge at Sarova Hilltop Hotel.")
    print("I can help you with information about our hotel, services,")
    print("and attractions in Nairobi.")
    print("\nType 'exit' or 'quit' to end the conversation.")
    print("-" * 60)

    while True:
        try:
            user_input = input("\nYou: ").strip()

            if user_input.lower() in ["exit", "quit", "bye"]:
                print("\nSam: Thank you for chatting with us! We look forward to welcoming you to Sarova Hilltop Hotel. Karibu! (Welcome!)")
                break

            if not user_input:
                print("\nSam: Please type your question or message.")
                continue

            print("\nSam: Thinking...")
            response = query_llm(user_input)
            print(f"\nSam: {response}")

        except KeyboardInterrupt:
            print("\n\nSam: Thank you for visiting! Have a wonderful day. Karibu tena! (Welcome back!)")
            break
        except Exception as e:
            print(f"\nError: {e}")


if __name__ == "__main__":
    main()

Commit with the message: "feat: add CLI chatbot interface with LangChain"
```

### Prompt 9: Create Flask Web Application

```
Create a Python script at `scripts/02_03_flask_app.py` in `/workspace/sarova-hotel-chatbot` with the following content:

"""
Flask Web Application for Hotel Chatbot
Description: Web-based chatbot interface for Sarova Hilltop Hotel.
"""

import os
from flask import Flask, render_template, request, jsonify
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate

app = Flask(__name__)

# Initialize OpenAI client
llm = ChatOpenAI(
    model=os.environ.get("OPENAI_MODEL", "gpt-3.5-turbo"),
    temperature=0,
    openai_api_key=os.environ.get("OPENAI_API_KEY")
)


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


# Create the prompt template
hotel_context = load_context()

hotel_assistant_template = hotel_context + """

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

hotel_assistant_prompt_template = PromptTemplate(
    input_variables=["question"],
    template=hotel_assistant_template
)

llm_chain = hotel_assistant_prompt_template | llm


def query_llm(question):
    """Send a query to the LLM and return the response."""
    response = llm_chain.invoke({"question": question})
    return response


@app.route("/")
def index():
    """Render the main chat interface."""
    return render_template("index.html")


@app.route("/chatbot", methods=["POST"])
def chatbot():
    """Handle chatbot API requests."""
    try:
        data = request.get_json()
        question = data.get("question", "")

        if not question:
            return jsonify({"error": "No question provided"}), 400

        response = query_llm(question)
        return jsonify({"response": response})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "hotel": "Sarova Hilltop Hotel"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "False").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)

Commit with the message: "feat: add Flask web application for chatbot"
```

---

## Phase 4: HTML Template with Modern CSS

### Prompt 10: Create HTML Template with Modern CSS

```
Create an HTML file at `templates/index.html` in `/workspace/sarova-hotel-chatbot` with the following content. This creates a modern, responsive chat interface with African safari-inspired styling:

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sarova Hilltop Hotel - Virtual Concierge</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;600;700&family=Inter:wght@300;400;500;600&display=swap" rel="stylesheet">
    <style>
        *, *::before, *::after {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        :root {
            --primary-dark: #1a3a2f;
            --primary-green: #2d5a3d;
            --primary-gold: #c9a962;
            --accent-terracotta: #c75b39;
            --accent-sunset: #e07b53;
            --white: #ffffff;
            --off-white: #f8f6f3;
            --light-gray: #e8e6e3;
            --medium-gray: #9a9590;
            --dark-gray: #3d3a37;
            --black: #1a1a1a;
            --shadow-sm: 0 2px 8px rgba(0, 0, 0, 0.08);
            --shadow-md: 0 4px 16px rgba(0, 0, 0, 0.12);
            --shadow-lg: 0 8px 32px rgba(0, 0, 0, 0.16);
            --space-xs: 4px;
            --space-sm: 8px;
            --space-md: 16px;
            --space-lg: 24px;
            --space-xl: 32px;
            --space-2xl: 48px;
            --radius-sm: 4px;
            --radius-md: 8px;
            --radius-lg: 16px;
            --radius-xl: 24px;
            --radius-full: 9999px;
        }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: linear-gradient(135deg, var(--primary-dark) 0%, var(--primary-green) 100%);
            min-height: 100vh;
            color: var(--dark-gray);
            line-height: 1.6;
            -webkit-font-smoothing: antialiased;
        }

        .app-container {
            max-width: 480px;
            margin: 0 auto;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            padding: var(--space-md);
        }

        .header {
            background: var(--white);
            border-radius: var(--radius-xl);
            padding: var(--space-xl);
            margin-bottom: var(--space-lg);
            box-shadow: var(--shadow-lg);
            text-align: center;
            position: relative;
            overflow: hidden;
        }

        .header::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 6px;
            background: linear-gradient(90deg, var(--primary-gold), var(--accent-terracotta), var(--primary-gold));
        }

        .hotel-logo {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: var(--space-md);
            margin-bottom: var(--space-md);
        }

        .hotel-icon {
            width: 48px;
            height: 48px;
            background: linear-gradient(135deg, var(--primary-gold), var(--accent-terracotta));
            border-radius: var(--radius-md);
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .hotel-icon svg {
            width: 28px;
            height: 28px;
            fill: var(--white);
        }

        .hotel-name {
            font-family: 'Playfair Display', serif;
            font-size: 1.5rem;
            font-weight: 700;
            color: var(--primary-dark);
            letter-spacing: -0.5px;
        }

        .hotel-tagline {
            font-size: 0.875rem;
            color: var(--medium-gray);
            font-weight: 400;
        }

        .concierge-badge {
            display: inline-flex;
            align-items: center;
            gap: var(--space-xs);
            background: var(--off-white);
            padding: var(--space-xs) var(--space-md);
            border-radius: var(--radius-full);
            margin-top: var(--space-md);
            font-size: 0.75rem;
            color: var(--primary-green);
            font-weight: 500;
        }

        .concierge-badge::before {
            content: '';
            width: 8px;
            height: 8px;
            background: var(--primary-green);
            border-radius: 50%;
            animation: pulse 2s infinite;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }

        .chat-container {
            flex: 1;
            background: var(--white);
            border-radius: var(--radius-xl);
            box-shadow: var(--shadow-lg);
            display: flex;
            flex-direction: column;
            overflow: hidden;
            margin-bottom: var(--space-lg);
        }

        .chat-header {
            background: var(--primary-dark);
            color: var(--white);
            padding: var(--space-lg);
            display: flex;
            align-items: center;
            gap: var(--space-md);
        }

        .chat-avatar {
            width: 44px;
            height: 44px;
            background: linear-gradient(135deg, var(--primary-gold), var(--accent-sunset));
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-family: 'Playfair Display', serif;
            font-weight: 700;
            font-size: 1.125rem;
            color: var(--white);
        }

        .chat-info h2 {
            font-family: 'Playfair Display', serif;
            font-size: 1.125rem;
            font-weight: 600;
            margin-bottom: 2px;
        }

        .chat-info p {
            font-size: 0.75rem;
            opacity: 0.8;
        }

        .chat-messages {
            flex: 1;
            overflow-y: auto;
            padding: var(--space-lg);
            background: var(--off-white);
            display: flex;
            flex-direction: column;
            gap: var(--space-md);
        }

        .message {
            display: flex;
            gap: var(--space-sm);
            max-width: 85%;
            animation: slideIn 0.3s ease-out;
        }

        @keyframes slideIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .message.user {
            align-self: flex-end;
            flex-direction: row-reverse;
        }

        .message.bot {
            align-self: flex-start;
        }

        .message-avatar {
            width: 32px;
            height: 32px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            font-size: 0.875rem;
            font-weight: 600;
        }

        .message.user .message-avatar {
            background: var(--primary-green);
            color: var(--white);
        }

        .message.bot .message-avatar {
            background: var(--primary-gold);
            color: var(--white);
        }

        .message-content {
            padding: var(--space-md) var(--space-lg);
            border-radius: var(--radius-lg);
            font-size: 0.9375rem;
            line-height: 1.5;
        }

        .message.user .message-content {
            background: var(--primary-dark);
            color: var(--white);
            border-bottom-right-radius: var(--radius-sm);
        }

        .message.bot .message-content {
            background: var(--white);
            color: var(--dark-gray);
            border-bottom-left-radius: var(--radius-sm);
            box-shadow: var(--shadow-sm);
        }

        .message-time {
            font-size: 0.625rem;
            color: var(--medium-gray);
            margin-top: var(--space-xs);
            padding: 0 var(--space-sm);
        }

        .message.user .message-time {
            text-align: right;
        }

        .typing-indicator {
            display: flex;
            align-items: center;
            gap: 4px;
            padding: var(--space-md) var(--space-lg);
            background: var(--white);
            border-radius: var(--radius-lg);
            box-shadow: var(--shadow-sm);
            width: fit-content;
        }

        .typing-dot {
            width: 8px;
            height: 8px;
            background: var(--medium-gray);
            border-radius: 50%;
            animation: typingBounce 1.4s infinite ease-in-out;
        }

        .typing-dot:nth-child(1) { animation-delay: 0s; }
        .typing-dot:nth-child(2) { animation-delay: 0.2s; }
        .typing-dot:nth-child(3) { animation-delay: 0.4s; }

        @keyframes typingBounce {
            0%, 60%, 100% { transform: translateY(0); }
            30% { transform: translateY(-4px); }
        }

        .input-area {
            background: var(--white);
            padding: var(--space-lg);
            border-top: 1px solid var(--light-gray);
        }

        .input-wrapper {
            display: flex;
            gap: var(--space-sm);
            align-items: flex-end;
        }

        .input-container {
            flex: 1;
            position: relative;
        }

        .chat-input {
            width: 100%;
            padding: var(--space-md) var(--space-lg);
            border: 2px solid var(--light-gray);
            border-radius: var(--radius-lg);
            font-family: 'Inter', sans-serif;
            font-size: 0.9375rem;
            color: var(--dark-gray);
            transition: border-color 0.2s ease, box-shadow 0.2s ease;
            resize: none;
            min-height: 48px;
            max-height: 120px;
        }

        .chat-input:focus {
            outline: none;
            border-color: var(--primary-green);
            box-shadow: 0 0 0 3px rgba(45, 90, 61, 0.1);
        }

        .chat-input::placeholder {
            color: var(--medium-gray);
        }

        .send-button {
            width: 48px;
            height: 48px;
            background: linear-gradient(135deg, var(--primary-gold), var(--accent-terracotta));
            border: none;
            border-radius: var(--radius-lg);
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
            flex-shrink: 0;
        }

        .send-button:hover {
            transform: scale(1.05);
            box-shadow: var(--shadow-md);
        }

        .send-button:active {
            transform: scale(0.95);
        }

        .send-button svg {
            width: 20px;
            height: 20px;
            fill: var(--white);
        }

        .send-button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
            transform: none;
        }

        .quick-actions {
            display: flex;
            gap: var(--space-sm);
            flex-wrap: wrap;
            margin-bottom: var(--space-md);
        }

        .quick-action {
            padding: var(--space-xs) var(--space-md);
            background: var(--off-white);
            border: 1px solid var(--light-gray);
            border-radius: var(--radius-full);
            font-size: 0.75rem;
            color: var(--primary-green);
            cursor: pointer;
            transition: all 0.2s ease;
        }

        .quick-action:hover {
            background: var(--primary-green);
            color: var(--white);
            border-color: var(--primary-green);
        }

        .footer {
            text-align: center;
            color: rgba(255, 255, 255, 0.7);
            font-size: 0.75rem;
            padding: var(--space-md);
        }

        .footer a {
            color: var(--primary-gold);
            text-decoration: none;
        }

        .chat-messages::-webkit-scrollbar {
            width: 6px;
        }

        .chat-messages::-webkit-scrollbar-track {
            background: transparent;
        }

        .chat-messages::-webkit-scrollbar-thumb {
            background: var(--light-gray);
            border-radius: 3px;
        }

        .chat-messages::-webkit-scrollbar-thumb:hover {
            background: var(--medium-gray);
        }

        @media (max-width: 480px) {
            .app-container {
                padding: var(--space-sm);
            }

            .header {
                padding: var(--space-lg);
            }

            .hotel-name {
                font-size: 1.25rem;
            }

            .message {
                max-width: 90%;
            }
        }

        .welcome-message {
            text-align: center;
            padding: var(--space-2xl);
        }

        .welcome-icon {
            width: 64px;
            height: 64px;
            background: linear-gradient(135deg, var(--primary-gold), var(--accent-sunset));
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto var(--space-lg);
        }

        .welcome-icon svg {
            width: 32px;
            height: 32px;
            fill: var(--white);
        }

        .welcome-message h3 {
            font-family: 'Playfair Display', serif;
            font-size: 1.25rem;
            color: var(--primary-dark);
            margin-bottom: var(--space-sm);
        }

        .welcome-message p {
            font-size: 0.875rem;
            color: var(--medium-gray);
            margin-bottom: var(--space-lg);
        }

        .error-toast {
            position: fixed;
            bottom: var(--space-2xl);
            left: 50%;
            transform: translateX(-50%) translateY(100px);
            background: var(--accent-terracotta);
            color: var(--white);
            padding: var(--space-md) var(--space-xl);
            border-radius: var(--radius-lg);
            box-shadow: var(--shadow-lg);
            font-size: 0.875rem;
            opacity: 0;
            transition: all 0.3s ease;
            z-index: 1000;
        }

        .error-toast.show {
            opacity: 1;
            transform: translateX(-50%) translateY(0);
        }
    </style>
</head>
<body>
    <div class="app-container">
        <header class="header">
            <div class="hotel-logo">
                <div class="hotel-icon">
                    <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                        <path d="M19 7h-8v8H3V7H1v10h2v3c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2v-3h2V7h-4zm0 13H5v-3h14v3zM9 11h6v2H9v-2z"/>
                    </svg>
                </div>
                <div>
                    <h1 class="hotel-name">Sarova Hilltop Hotel</h1>
                    <p class="hotel-tagline">Nairobi, Kenya</p>
                </div>
            </div>
            <div class="concierge-badge">
                <span>Sam is online</span>
            </div>
        </header>

        <div class="chat-container">
            <div class="chat-header">
                <div class="chat-avatar">S</div>
                <div class="chat-info">
                    <h2>Virtual Concierge - Sam</h2>
                    <p>Here to assist with your inquiries</p>
                </div>
            </div>

            <div class="chat-messages" id="chat-messages">
                <div class="welcome-message">
                    <div class="welcome-icon">
                        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                            <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 3c1.66 0 3 1.34 3 3s-1.34 3-3 3-3-1.34-3-3 1.34-3 3-3zm0 14.2c-2.5 0-4.71-1.28-6-3.22.03-1.99 4-3.08 6-3.08 1.99 0 5.97 1.09 6 3.08-1.29 1.94-3.5 3.22-6 3.22z"/>
                        </svg>
                    </div>
                    <h3>Welcome to Sarova Hilltop!</h3>
                    <p>Karibu! I'm Sam, your virtual concierge. How may I assist you today?</p>
                    <div class="quick-actions">
                        <button class="quick-action" onclick="askQuestion('What are the check-in and check-out times?')">Check-in/out times</button>
                        <button class="quick-action" onclick="askQuestion('Tell me about your restaurants')">Restaurants</button>
                        <button class="quick-action" onclick="askQuestion('What nearby attractions can I visit?')">Attractions</button>
                    </div>
                </div>
            </div>

            <div class="input-area">
                <div class="input-wrapper">
                    <div class="input-container">
                        <textarea
                            class="chat-input"
                            id="user-input"
                            placeholder="Type your message..."
                            rows="1"
                            onkeydown="handleKeyDown(event)"
                            oninput="autoResize(this)"
                        ></textarea>
                    </div>
                    <button class="send-button" id="send-btn" onclick="sendMessage()">
                        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                            <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/>
                        </svg>
                    </button>
                </div>
            </div>
        </div>

        <footer class="footer">
            <p>Sarova Hilltop Hotel, Westlands, Nairobi | <a href="tel:+254201234567">+254 20 123 4567</a></p>
        </footer>
    </div>

    <div class="error-toast" id="error-toast"></div>

    <script>
        const chatContainer = document.getElementById('chat-messages');
        const userInput = document.getElementById('user-input');
        const sendBtn = document.getElementById('send-btn');

        function handleKeyDown(event) {
            if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                sendMessage();
            }
        }

        function autoResize(textarea) {
            textarea.style.height = 'auto';
            textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
        }

        function askQuestion(question) {
            userInput.value = question;
            sendMessage();
        }

        function removeWelcomeMessage() {
            const welcome = document.querySelector('.welcome-message');
            if (welcome) {
                welcome.remove();
            }
        }

        function formatTime() {
            const now = new Date();
            return now.toLocaleTimeString('en-US', {
                hour: '2-digit',
                minute: '2-digit',
                hour12: true
            });
        }

        function addMessage(sender, message, showTime = true) {
            removeWelcomeMessage();

            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${sender}`;

            const avatar = sender === 'user' ? 'Y' : 'S';

            messageDiv.innerHTML = \`
                <div class="message-avatar">\${avatar}</div>
                <div>
                    <div class="message-content">\${escapeHtml(message)}</div>
                    \${showTime ? \`<div class="message-time">\${formatTime()}</div>\` : ''}
                </div>
            \`;

            chatContainer.appendChild(messageDiv);
            chatContainer.scrollTop = chatContainer.scrollHeight;
        }

        function addTypingIndicator() {
            const typingDiv = document.createElement('div');
            typingDiv.className = 'message bot';
            typingDiv.id = 'typing-indicator';
            typingDiv.innerHTML = \`
                <div class="message-avatar">S</div>
                <div class="typing-indicator">
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                </div>
            \`;
            chatContainer.appendChild(typingDiv);
            chatContainer.scrollTop = chatContainer.scrollHeight;
        }

        function removeTypingIndicator() {
            const typing = document.getElementById('typing-indicator');
            if (typing) {
                typing.remove();
            }
        }

        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML.replace(/\\n/g, '<br>');
        }

        function showError(message) {
            const toast = document.getElementById('error-toast');
            toast.textContent = message;
            toast.classList.add('show');
            setTimeout(() => {
                toast.classList.remove('show');
            }, 3000);
        }

        async function sendMessage() {
            const userMessage = userInput.value.trim();

            if (!userMessage) {
                return;
            }

            addMessage('user', userMessage);
            userInput.value = '';
            userInput.style.height = 'auto';

            sendBtn.disabled = true;

            addTypingIndicator();

            try {
                const response = await fetch('/chatbot', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ question: userMessage }),
                });

                removeTypingIndicator();

                if (!response.ok) {
                    throw new Error('Failed to get response');
                }

                const data = await response.json();

                if (data.error) {
                    throw new Error(data.error);
                }

                addMessage('bot', data.response);

            } catch (error) {
                removeTypingIndicator();
                showError('Sorry, I encountered an error. Please try again.');
                console.error('Error:', error);
            } finally {
                sendBtn.disabled = false;
                userInput.focus();
            }
        }

        window.addEventListener('load', () => {
            userInput.focus();
        });
    </script>
</body>
</html>
```

Commit with the message: "feat: add modern HTML interface with African safari theme CSS"
```

---

## Phase 5: Project Documentation

### Prompt 11: Create Requirements File

```
Create a `requirements.txt` file in `/workspace/sarova-hotel-chatbot` with the following content:

# Sarova Hilltop Hotel Chatbot - Dependencies

# Web Framework
Flask>=2.3.0
Werkzeug>=2.3.0

# OpenAI Integration
openai>=1.0.0

# LangChain for LLM orchestration
langchain>=0.0.350
langchain-openai>=0.0.2

# PDF Processing
PyMuPDF>=1.23.0

# Web Scraping
requests>=2.31.0
beautifulsoup4>=4.12.0

# Environment Management
python-dotenv>=1.0.0

# Development & Testing
pytest>=7.4.0
pytest-flask>=1.2.0

# Production Server
gunicorn>=21.2.0

Commit with the message: "feat: add Python dependencies"
```

### Prompt 12: Create README Documentation

```
Create a `README.md` file in `/workspace/sarova-hotel-chatbot` with the following content:

# Sarova Hilltop Hotel - Virtual Concierge Chatbot

A personalized AI-powered chatbot for Sarova Hilltop Hotel, a luxury hotel in Nairobi, Kenya. The chatbot uses OpenAI's language models and LangChain to provide guests with information about hotel services, amenities, dining options, and local attractions.

## Overview

This project demonstrates how to build a context-aware chatbot for the hospitality industry. The chatbot is designed to:

- Answer questions about hotel accommodations, services, and facilities
- Provide information about dining options and local attractions
- Handle booking inquiries and special requests
- Maintain a professional and warm tone reflecting Kenyan hospitality

## Project Structure

```
sarova-hotel-chatbot/
├── data/
│   ├── Sarova-Hotel.txt       # Hotel information text
│   ├── pdf_text.txt           # Extracted PDF content
│   ├── website_text.txt       # Scraped website content
│   └── keywords.txt           # Extracted keywords
├── scripts/
│   ├── 01_02_extract_pdf.py   # PDF text extraction
│   ├── 01_03_scrape_website.py # Website scraping
│   ├── 02_01_extract_keywords.py # Keyword extraction
│   ├── 02_02_chatbot_cli.py   # CLI chatbot interface
│   └── 02_03_flask_app.py    # Flask web application
├── templates/
│   └── index.html             # Web interface
├── requirements.txt           # Python dependencies
├── README.md                  # This file
└── .env.example               # Environment variables template
```

## Setup

### Prerequisites

- Python 3.9 or higher
- OpenAI API key

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/OumaCavin/sarova-hotel-chatbot.git
   cd sarova-hotel-chatbot
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env and add your OpenAI API key
   ```

5. Run the application:
   ```bash
   python scripts/02_03_flask_app.py
   ```

6. Open your browser and visit: http://localhost:5000

## Usage

### Web Interface

The web interface provides a modern, responsive chat experience with:

- Real-time message display
- Typing indicators
- Quick action buttons for common questions
- Professional hotel branding

### CLI Interface

For testing or terminal-based interaction:

```bash
python scripts/02_02_chatbot_cli.py
```

### Data Preparation Scripts

#### Extract PDF Content
```bash
python scripts/01_02_extract_pdf.py
```

#### Scrape Website
```bash
python scripts/01_03_scrape_website.py
```

#### Extract Keywords
```bash
python scripts/02_01_extract_keywords.py
```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| OPENAI_API_KEY | Your OpenAI API key | Yes |
| FLASK_DEBUG | Enable Flask debug mode | No |
| PORT | Server port (default: 5000) | No |

## Technology Stack

- Flask - Web framework
- LangChain - LLM orchestration
- OpenAI - Language model (GPT-3.5-turbo-instruct)
- PyMuPDF - PDF text extraction
- BeautifulSoup4 - Web scraping

## Features

- Context-aware responses using hotel-specific information
- Professional concierge persona ("Sam")
- Elegant, responsive web interface
- Mobile-friendly design
- Quick action buttons for common questions
- Real-time typing indicators
- Error handling and user feedback

## Kenyan Hospitality Theme

The chatbot embodies Kenyan hospitality with:

- Warm, welcoming greetings ("Karibu" - Welcome)
- Information about local attractions
- Authentic Kenyan cuisine references
- Safari and adventure package information
- Local contact details and services

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT License

## Contact

**Sarova Hilltop Hotel**
- Address: Hilltop Road, Westlands, Nairobi, Kenya
- Phone: +254 20 123 4567
- Email: reservations@sarovahilltop.com

---

*Karibu Sana!* (Welcome Most!)
```

---

## Phase 6: Git Operations

### Prompt 13: Create Initial Commit

```
Stage all files in `/workspace/sarova-hotel-chatbot` and create an initial commit with the following message:

"feat: initialize Sarova Hilltop Hotel chatbot project

- Add project structure with data, scripts, and templates directories
- Create hotel context data for Sarova Hilltop Hotel (Kenyan hotel)
- Add PDF extraction script for hotel documentation
- Add website scraping script for online content
- Add keyword extraction using OpenAI
- Create CLI chatbot interface with LangChain
- Create Flask web application
- Add responsive HTML interface with modern CSS styling
- Include requirements.txt and README documentation

Features:
- Kenyan hospitality theme with Swahili greetings
- Professional concierge persona (Sam)
- Modern, responsive web interface
- Mobile-friendly design
- Quick action buttons for common questions
- Real-time typing indicators"
```

### Prompt 14: Push to GitHub

```
Add a remote named "origin" pointing to "https://ghp_YOUR_TOKEN@github.com/OumaCavin/sarova-hotel-chatbot.git" and push the main branch to the remote.
```

---

## Important Notes for LLM Execution

1. **Git Configuration**: Set Git user.name to "OumaCavin" and user.email to "cavin.otieno012@gmail.com" BEFORE creating any commits.

2. **No External References**: Ensure that no file contains references to external AI services, agent names, or any strings that identify the system that generated the code.

3. **English Only**: All code, comments, documentation, and user-facing text must be in English. No Chinese characters or other non-English text.

4. **Author Attribution**: Do not add author bylines or attribution comments in the code files themselves. Author information should only appear in the Git commit history.

5. **Follow Sequence**: Execute prompts in order (1-14) as each builds upon the previous work.

6. **Environment Variables**: The code uses `os.environ.get("OPENAI_API_KEY")` for the OpenAI API key, following OpenAI-compatible conventions.

7. **No External Tool References**: Ensure that no file contains strings identifying the AI assistant or tooling that produced the code, and no agent-name or agent-email identifiers.

---

## Reproduction Summary

When all 14 prompts are executed in sequence by an LLM, the result is:

- A complete Flask web application for a Kenyan hotel chatbot
- Modern, responsive HTML/CSS interface with African safari-inspired design
- OpenAI/LangChain integration for natural language responses
- All code properly attributed to "OumaCavin" in Git history
- Fully documented project with README and requirements.txt
- GitHub repository ready for deployment

**Repository URL:** https://github.com/OumaCavin/sarova-hotel-chatbot
