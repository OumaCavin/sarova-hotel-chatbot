"""
Flask Web Application for Hotel Chatbot
Author: Cavin Otieno
Description: Web-based chatbot interface for Sarova Hilltop Hotel.
"""

import os
from flask import Flask, render_template, request, jsonify
from langchain_openai import OpenAI
from langchain.prompts import PromptTemplate

app = Flask(__name__)

# Initialize OpenAI client
llm = OpenAI(
    model="gpt-3.5-turbo-instruct",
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
