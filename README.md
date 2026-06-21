# Sarova Hilltop Hotel - Virtual Concierge Chatbot

A personalized AI-powered chatbot for Sarova Hilltop Hotel, a luxury hotel in Nairobi, Kenya. The chatbot uses OpenAI's language models and LangChain to provide guests with information about hotel services, amenities, dining options, and local attractions.

## Author

**Cavin Otieno**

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
│   ├── website_text.txt        # Scraped website content
│   └── keywords.txt           # Extracted keywords
├── scripts/
│   ├── 01_02_extract_pdf.py   # PDF text extraction
│   ├── 01_03_scrape_website.py # Website scraping
│   ├── 02_01_extract_keywords.py # Keyword extraction
│   ├── 02_02_chatbot_cli.py   # CLI chatbot interface
│   └── 02_03_flask_app.py     # Flask web application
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
   source venv/bin/activate  # On Windows: venv\Scripts\activate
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

6. Open your browser and visit: `http://localhost:5000`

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
| `OPENAI_API_KEY` | Your OpenAI API key | Yes |
| `FLASK_DEBUG` | Enable Flask debug mode | No |
| `PORT` | Server port (default: 5000) | No |

## Technology Stack

- **Flask** - Web framework
- **LangChain** - LLM orchestration
- **OpenAI** - Language model (GPT-3.5-turbo-instruct)
- **PyMuPDF** - PDF text extraction
- **BeautifulSoup4** - Web scraping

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
