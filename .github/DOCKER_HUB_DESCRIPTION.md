# Sarova Hilltop Hotel Chatbot

AI-powered virtual concierge chatbot for Sarova Hilltop Hotel in Nairobi, Kenya.

## Features

- Context-aware responses using LangChain and OpenAI
- Rate limiting and input sanitization
- Sentiment analysis with escalation triggers
- Conversation history memory
- Swahili language support
- File upload for booking inquiries
- Modern African safari-themed UI
- Docker containerized

## Quick Start

```bash
# Run with Docker
docker run -p 5000:5000 \
  -e OPENAI_API_KEY=your_api_key \
  ghcr.io/oumacavin/sarova-chatbot:latest
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| OPENAI_API_KEY | Your OpenAI API key | Yes |
| SECRET_KEY | Flask secret key | No |
| FLASK_DEBUG | Enable debug mode | No |
| PORT | Server port (default: 5000) | No |

## Documentation

For full documentation, visit our [GitHub repository](https://github.com/OumaCavin/sarova-hotel-chatbot).

---

*Karibu Sana!* (Welcome Most!)
