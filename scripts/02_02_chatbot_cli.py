"""
Hotel Chatbot - Command Line Interface
Author: Cavin Otieno
Description: Interactive CLI chatbot for Sarova Hilltop Hotel using LangChain and OpenAI.
"""

import os

from langchain.prompts import PromptTemplate
from langchain_openai import OpenAI

# Initialize OpenAI client
llm = OpenAI(
    model="gpt-3.5-turbo-instruct",
    temperature=0,
    openai_api_key=os.environ.get("OPENAI_API_KEY"),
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
    input_variables=["question"], template=hotel_assistant_template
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
                print(
                    "\nSam: Thank you for chatting with us! We look forward to welcoming you to Sarova Hilltop Hotel. Karibu! (Welcome!)"
                )
                break

            if not user_input:
                print("\nSam: Please type your question or message.")
                continue

            print("\nSam: Thinking...")
            response = query_llm(user_input)
            print(f"\nSam: {response}")

        except KeyboardInterrupt:
            print(
                "\n\nSam: Thank you for visiting! Have a wonderful day. Karibu tena! (Welcome back!)"
            )
            break
        except Exception as e:
            print(f"\nError: {e}")


if __name__ == "__main__":
    main()
