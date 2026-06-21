"""
Keyword Extraction Script
Author: Cavin Otieno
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
