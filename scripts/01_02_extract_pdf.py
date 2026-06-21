"""
PDF Text Extraction Script
Author: Cavin Otieno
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
