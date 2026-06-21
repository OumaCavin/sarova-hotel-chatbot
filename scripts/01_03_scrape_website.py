"""
Website Scraping Script
Author: Cavin Otieno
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
