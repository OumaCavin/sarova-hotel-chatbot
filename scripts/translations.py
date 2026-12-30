"""
Multi-Language Support for Hotel Chatbot
Author: Cavin Otieno
Description: Provides language detection and translation for chatbot interactions.
"""

import re
import unicodedata
from typing import Dict, Optional

# Supported languages
SUPPORTED_LANGUAGES = {
    "en": "English",
    "sw": "Swahili",
    "fr": "French",
    "de": "German",
    "es": "Spanish",
    "zh": "Chinese",
    "ar": "Arabic",
}

# Common phrases for each language. Indicators are matched as whole words so
# that a word shared with English (for example "reservation") cannot trigger a
# false positive in another language.
LANGUAGE_INDICATORS = {
    "sw": [
        "jambo",
        "karibu",
        "asante",
        "habari",
        "kwaheri",
        "mambo",
        "vizuri",
        "sawa",
        "ndiyo",
        "hapana",
        "poa",
        "asante sana",
        "karibu sana",
    ],
    "fr": [
        "bonjour",
        "merci",
        "au revoir",
        "bonsoir",
        "salut",
        "s'il vous plait",
        "combien",
        "l'hotel",
        "la chambre",
        "chambre",
        "je voudrais",
        "je veux",
        "reservation",
        "reserver",
        "combien coute",
    ],
    "de": [
        "guten tag",
        "guten morgen",
        "danke",
        "auf wiedersehen",
        "zimmer",
        "bitte",
        "wie viel",
        "buchung",
        "buchen",
        "ich mochte",
        "ich will",
        "brauche",
    ],
    "es": [
        "hola",
        "gracias",
        "adios",
        "buenos dias",
        "buenas tardes",
        "habitacion",
        "por favor",
        "cuanto",
        "reserva",
        "reservar",
        "quiero",
        "necesito",
    ],
    "zh": ["nihao", "xiexie", "zaijian", "jiudian", "fangjian", "qingguang", "zenme"],
    "ar": ["ahlan", "shukran", "ma'a salama", "funduq", "ghurfa", "min fadlak"],
}

# Localized note shown when a guest writes in a language that is detected but
# does not have a prepared translation for the specific intent.
GENERAL_RESPONSE_NOTES = {
    "sw": "Majibu kamili ya Kiswahili inapatikana kwa ombi.",
    "fr": "La reponse complete en francais est disponible sur demande.",
    "de": "Die vollstaendige Antwort auf Deutsch ist auf Anfrage verfuegbar.",
    "es": "La respuesta completa en espanol esta disponible a pedido.",
    "zh": "The complete response in the selected language is available on request.",
    "ar": "The complete response in the selected language is available on request.",
}

# Greetings and responses in different languages
TRANSLATIONS = {
    "welcome": {
        "en": "Welcome to Sarova Hilltop Hotel! I'm Sam, your virtual concierge. How may I assist you today?",
        "sw": "Karibu sana kwa Sarova Hilltop Hotel! Mimi ni Sam, msaidizi wako wa kibinfsi. Nikusaidieje leo?",
        "fr": "Bienvenue a Sarova Hilltop Hotel! Je suis Sam, votre concierge virtuel. Comment puis-je vous aider aujourd'hui?",
        "de": "Willkommen im Sarova Hilltop Hotel! Ich bin Sam, Ihr virtueller Concierge. Wie kann ich Ihnen heute helfen?",
        "es": "Bienvenido al Sarova Hilltop Hotel! Soy Sam, su conserje virtual. Como puedo ayudarle hoy?",
    },
    "thank_you": {
        "en": "Thank you for your message!",
        "sw": "Asante kwa ujumbe wako!",
        "fr": "Merci pour votre message!",
        "de": "Vielen Dank fur Ihre Nachricht!",
        "es": "Gracias por su mensaje!",
    },
    "check_in": {
        "en": "Check-in time is 14:00 (2:00 PM) and check-out time is 12:00 (12:00 PM).",
        "sw": "Wakati wa kuingia ni 14:00 na wakati wa kuondoka ni 12:00.",
        "fr": "L'heure d'arrivee est 14h00 et le depart est 12h00.",
        "de": "Check-in ist um 14:00 Uhr und Check-out um 12:00 Uhr.",
        "es": "La hora de entrada es a las 14:00 y la salida a las 12:00.",
    },
    "restaurant_info": {
        "en": "We have several dining options: The Panorama Restaurant (International), Tastes of Kenya (Authentic Kenyan), The Coffee Lounge, and The Rooftop Bar. Reservations are recommended.",
        "sw": "Tuna chaguzi kadhaa za kula: Panorama Restaurant, Tastes of Kenya, Coffee Lounge, na Rooftop Bar.",
        "fr": "Nous avons plusieurs options de restauration: The Panorama Restaurant, Tastes of Kenya, The Coffee Lounge et The Rooftop Bar.",
        "de": "Wir haben mehrere Verpflegungsmoglichkeiten: The Panorama Restaurant, Tastes of Kenya, The Coffee Lounge und The Rooftop Bar.",
        "es": "Tenemos varias opciones de restauracion: The Panorama Restaurant, Tastes of Kenya, The Coffee Lounge y The Rooftop Bar.",
    },
    "contact_info": {
        "en": "Contact us at: Phone: +254 708 101 604, Email: reservations@sarovahilltop.com",
        "sw": "Wasiliana nasi kupitia: Simu: +254 708 101 604, Barua pepe: reservations@sarovahilltop.com",
        "fr": "Contactez-nous au: Tel: +254 708 101 604, Email: reservations@sarovahilltop.com",
        "de": "Kontaktieren Sie uns unter: Tel: +254 708 101 604, E-Mail: reservations@sarovahilltop.com",
        "es": "Contactenos en: Tel: +254 708 101 604, Email: reservations@sarovahilltop.com",
    },
    "safari_info": {
        "en": "We offer exciting safari packages to Amboseli, Maasai Mara, Mount Kenya, and Lake Nakuru. Contact our tours desk for details!",
        "sw": "Tunatoa mafungu ya kusafiri ya kuvutia kwenda Amboseli, Maasai Mara, Mountain Kenya, na Lake Nakuru.",
        "fr": "Nous proposons des forfaits safari passionnants vers Amboseli, Maasai Mara, Mont Kenya et Lac Nakuru.",
        "de": "Wir bieten aufregende Safari-Pakete nach Amboseli, Maasai Mara, Mount Kenya und Lake Nakuru an.",
        "es": "Ofrecemos emocionantes paquetes de safari a Amboseli, Maasai Mara, Monte Kenya y Lago Nakuru.",
    },
    "out_of_scope": {
        "en": "I'm sorry, I'm specifically here to assist with anything related to Sarova Hilltop Hotel. For other inquiries, please contact our main reception at +254 708 101 604.",
        "sw": "Pole, niko hapa kusaidia kuhusu Sarova Hilltop Hotel. Kwa maswali mengine, tafadhali wasiliana na ofisi yetu kuu kwa +254 708 101 604.",
        "fr": "Desole, je suis ici specialises dans l'assistance concernant le Sarova Hilltop Hotel. Pour d'autres demandes, contactez notre reception au +254 708 101 604.",
        "de": "Entschuldigung, ich bin hier speziell um bei Sarova Hilltop Hotel-Angelegenheiten zu helfen. Fur andere Anfragen kontaktieren Sie bitte unsere Rezeption unter +254 708 101 604.",
        "es": "Lo siento, estoy aqui especificamente para ayudar con cualquier cosa relacionada con el Sarova Hilltop Hotel. Para otras consultas, comuniquese con nuestra recepcion principal en +254 708 101 604.",
    },
}


def strip_accents(text: str) -> str:
    """Remove diacritics so indicators match regardless of spelling."""
    return "".join(
        char
        for char in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(char)
    )


def matches_indicator(text: str, indicator: str) -> bool:
    """Return True when the indicator appears as a whole word in the text.

    A trailing plural is accepted, but a longer word that merely starts with
    the indicator is not. This keeps "reservation" (English) from matching the
    Spanish indicator "reserva".
    """
    pattern = r"(?<!\w)" + re.escape(indicator) + r"(?:s|es)?(?!\w)"
    return re.search(pattern, text) is not None


def detect_language(text: str) -> str:
    """
    Detect the language of the input text.
    Returns language code (en, sw, fr, de, etc.)
    """
    if not text:
        return "en"

    text_lower = strip_accents(text.lower())

    # Check for language-specific indicators
    scores = {}

    for lang_code, indicators in LANGUAGE_INDICATORS.items():
        score = sum(
            1
            for indicator in indicators
            if matches_indicator(text_lower, strip_accents(indicator))
        )
        if score > 0:
            scores[lang_code] = score

    # Return the language with highest score, or English as default. Ties are
    # broken by declaration order so the result is deterministic.
    if scores:
        order = list(LANGUAGE_INDICATORS)
        detected_lang = max(scores, key=lambda code: (scores[code], -order.index(code)))
        return detected_lang

    return "en"


def get_translation(key: str, language: str) -> str:
    """
    Get a translation for a key in the specified language.
    Falls back to English if translation not available.
    """
    if key not in TRANSLATIONS:
        return key

    translations = TRANSLATIONS[key]

    if language in translations:
        return translations[language]

    # Fallback to English
    return translations.get("en", key)


def is_supported_language(lang_code: str) -> bool:
    """Check if a language code is supported."""
    return lang_code in SUPPORTED_LANGUAGES


def get_language_name(lang_code: str) -> str:
    """Get the full name of a language from its code."""
    return SUPPORTED_LANGUAGES.get(lang_code, "English")


def detect_intent_with_language(text: str, language: str) -> Dict[str, any]:
    """
    Detect user intent based on text and language context.
    Returns intent type and relevant data.
    """
    text_lower = text.lower()

    # Check-in/check-out related
    if any(
        word in text_lower
        for word in [
            "check-in",
            "checkin",
            "check-in",
            "arrive",
            "arrival",
            "llegada",
            "arrivee",
        ]
    ):
        return {
            "intent": "check_in_out",
            "translation_key": "check_in",
            "language": language,
        }

    # Restaurant related
    if any(
        word in text_lower
        for word in [
            "restaurant",
            "food",
            "dining",
            "eat",
            "restaurant",
            "manger",
            "essen",
        ]
    ):
        return {
            "intent": "restaurant",
            "translation_key": "restaurant_info",
            "language": language,
        }

    # Safari related
    if any(
        word in text_lower for word in ["safari", "tour", "game", "reserve", "masai"]
    ):
        return {
            "intent": "safari",
            "translation_key": "safari_info",
            "language": language,
        }

    # Contact related
    if any(
        word in text_lower
        for word in ["contact", "phone", "email", "call", "contacto", "contactez"]
    ):
        return {
            "intent": "contact",
            "translation_key": "contact_info",
            "language": language,
        }

    # Greeting
    if any(
        word in text_lower
        for word in [
            "hello",
            "hi",
            "hey",
            "jambo",
            "bonjour",
            "hola",
            "guten",
            "nihao",
            "ahlan",
        ]
    ):
        return {
            "intent": "greeting",
            "translation_key": "welcome",
            "language": language,
        }

    # Thank you
    if any(
        word in text_lower
        for word in [
            "thank",
            "thanks",
            "merci",
            "danke",
            "gracias",
            "xiexie",
            "shukran",
        ]
    ):
        return {
            "intent": "thanks",
            "translation_key": "thank_you",
            "language": language,
        }

    return {"intent": "general", "translation_key": None, "language": language}


def get_multilingual_response(
    question: str, detected_language: str, llm_response: str = None
) -> str:
    """
    Generate a response that considers the detected language.
    If LLM response is available and language is English, use it.
    Otherwise, use translated responses.
    """
    if detected_language == "en" and llm_response:
        return llm_response

    # Get intent and appropriate translation
    intent_data = detect_intent_with_language(question, detected_language)

    if intent_data["translation_key"]:
        return get_translation(intent_data["translation_key"], detected_language)

    # For general queries, translate the LLM response if possible
    if llm_response and detected_language != "en":
        # A full translation API is not wired up yet, so the answer is returned
        # with a localized note explaining that a translated version exists.
        note = GENERAL_RESPONSE_NOTES.get(
            detected_language,
            f"[Response available in {get_language_name(detected_language)} upon request]",
        )
        return f"{llm_response}\n\n[{note}]"

    return llm_response or "How may I assist you?"
