/**
 * Hotel knowledge base retrieval, language detection and sentiment analysis.
 * Author: Cavin Otieno
 *
 * This is a faithful port of the Python implementation in
 * scripts/02_03_flask_app.py and scripts/translations.py so the edge
 * deployment answers exactly like the Flask deployment does.
 */

// Common English words excluded from keyword matching.
const STOP_WORDS = new Set([
  "the", "and", "for", "are", "but", "not", "you", "all", "can", "her", "was",
  "one", "our", "out", "has", "had", "his", "how", "its", "may", "did", "get",
  "any", "who", "would", "there", "their", "what", "about", "which", "when",
  "will", "with", "this", "that", "from", "have", "they", "been", "were",
  "please", "thank", "thanks", "hello", "tell", "know", "want", "need",
  "hotel", "sarova", "hilltop",
]);

// Guest vocabulary that maps onto the knowledge base headings.
export const HEADING_SYNONYMS = {
  accommodations: new Set([
    "room", "rooms", "suite", "suites", "bed", "bedroom", "stay",
  ]),
  dining: new Set([
    "restaurant", "restaurants", "food", "eat", "meal", "cuisine", "dinner",
    "lunch", "breakfast", "drinks", "bar", "cafe",
  ]),
  "facilities and services": new Set([
    "facility", "facilities", "amenities", "amenity", "service", "services",
    "gym", "pool", "spa", "wifi", "internet", "conference",
  ]),
  "local attractions": new Set([
    "near", "nearby", "attraction", "attractions", "tour", "tours", "museum",
    "park", "visit", "around", "shopping", "excursion",
  ]),
  "special packages": new Set([
    "package", "packages", "safari", "offer", "offers", "promotion", "deal",
    "honeymoon", "business",
  ]),
  "contact information": new Set([
    "contact", "phone", "email", "address", "reach", "call", "directions",
    "check", "checkout", "time",
  ]),
  "guest reviews": new Set(["review", "reviews", "feedback", "testimonials"]),
};

// Language indicators, matched as whole words.
const LANGUAGE_INDICATORS = {
  sw: ["jambo", "karibu", "asante", "habari", "kwaheri", "mambo", "vizuri",
      "sawa", "ndiyo", "hapana", "poa", "asante sana", "karibu sana"],
  fr: ["bonjour", "merci", "au revoir", "bonsoir", "salut", "s'il vous plait",
       "combien", "l'hotel", "la chambre", "chambre", "je voudrais", "je veux",
       "reservation", "reserver", "combien coute"],
  de: ["guten tag", "guten morgen", "danke", "auf wiedersehen", "zimmer",
       "bitte", "wie viel", "buchung", "buchen", "ich mochte", "ich will",
       "brauche"],
  es: ["hola", "gracias", "adios", "buenos dias", "buenas tardes",
       "habitacion", "por favor", "cuanto", "reserva", "reservar", "quiero",
       "necesito"],
  zh: ["nihao", "xiexie", "zaijian", "jiudian", "fangjian", "qingguang", "zenme"],
  ar: ["ahlan", "shukran", "ma'a salama", "funduq", "ghurfa", "min fadlak"],
};

const ESCALATION_KEYWORDS = [
  "angry", "frustrated", "terrible", "horrible", "worst", "awful",
  "complaint", "manager", "supervisor", "escalate", "lawsuit",
  " refund", "cancel", "demand", "emergency", "urgent", "immediately",
];

const NEGATIVE_KEYWORDS = [
  "bad", "poor", "disappointed", "unhappy", "upset", "problem",
  "issue", "wrong", "broken", "slow", "rude", "dirty", "cold",
];

const POSITIVE_KEYWORDS = [
  "thank", "great", "excellent", "amazing", "wonderful", "perfect",
  "love", "helpful", "friendly", "recommend", "best", "beautiful",
];

/** Remove diacritics so indicators match regardless of spelling. */
export function stripAccents(text) {
  return text.normalize("NFKD").replace(/[\u0300-\u036f]/g, "");
}

/** Split text into lowercase content tokens. */
export function tokenize(text) {
  const matches = text.toLowerCase().match(/[a-z0-9']+/g) || [];
  const tokens = new Set();
  for (const word of matches) {
    const clean = word.replace(/'/g, "");
    if (clean.length > 2 && !STOP_WORDS.has(clean)) {
      tokens.add(clean);
    }
  }
  return tokens;
}

/** Return true when the indicator appears as a whole word in the text. */
export function matchesIndicator(text, indicator) {
  const pattern = new RegExp(
    "(?<!\\w)" + escapeRegExp(indicator) + "(?:s|es)?(?!\\w)",
    "i"
  );
  return pattern.test(text);
}

function escapeRegExp(value) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

/** Detect the language of the input text. */
export function detectLanguage(text) {
  if (!text) {
    return "en";
  }

  const normalized = stripAccents(text.toLowerCase());
  const scores = {};

  for (const [code, indicators] of Object.entries(LANGUAGE_INDICATORS)) {
    let score = 0;
    for (const indicator of indicators) {
      if (matchesIndicator(normalized, stripAccents(indicator))) {
        score += 1;
      }
    }
    if (score > 0) {
      scores[code] = score;
    }
  }

  const codes = Object.keys(LANGUAGE_INDICATORS);
  const ranked = Object.keys(scores).sort((a, b) => {
    if (scores[b] !== scores[a]) {
      return scores[b] - scores[a];
    }
    return codes.indexOf(a) - codes.indexOf(b);
  });

  return ranked.length ? ranked[0] : "en";
}

/** Analyse sentiment and detect escalation triggers. */
export function analyzeSentiment(text) {
  const lower = (text || "").toLowerCase();

  for (const keyword of ESCALATION_KEYWORDS) {
    if (lower.includes(keyword)) {
      return "escalate";
    }
  }

  let score = 0;
  for (const keyword of NEGATIVE_KEYWORDS) {
    if (lower.includes(keyword)) {
      score -= 1;
    }
  }
  for (const keyword of POSITIVE_KEYWORDS) {
    if (lower.includes(keyword)) {
      score += 1;
    }
  }

  if (score > 0) {
    return "positive";
  }
  if (score < 0) {
    return "negative";
  }
  return "neutral";
}

/** Split the knowledge base into titled sections. */
export function splitSections(context) {
  const sections = [];
  let heading = "";
  let body = [];

  for (const line of context.split("\n")) {
    const stripped = line.trim();
    const isHeading =
      stripped &&
      stripped.length <= 40 &&
      stripped === stripped.toUpperCase() &&
      !stripped.startsWith("-") &&
      /[a-z]/i.test(stripped);

    if (isHeading) {
      if (heading || body.length) {
        sections.push([heading, body.join("\n").trim()]);
      }
      heading = stripped;
      body = [];
    } else {
      body.push(line);
    }
  }

  if (heading || body.length) {
    sections.push([heading, body.join("\n").trim()]);
  }

  return sections.filter(([title, text]) => title || text);
}

/** Return the knowledge base sections most relevant to the question. */
export function retrieveContext(context, question) {
  const sections = splitSections(context);
  if (!sections.length) {
    return "";
  }

  const questionTokens = tokenize(question);
  if (!questionTokens.size) {
    return sections[0][1];
  }

  const scored = [];
  for (const [heading, body] of sections) {
    const synonyms = HEADING_SYNONYMS[heading.trim().toLowerCase()] || new Set();
    const headingTokens = tokenize(heading);
    for (const synonym of synonyms) {
      headingTokens.add(synonym);
    }

    const bodyTokens = tokenize(body);
    if (!bodyTokens.size) {
      continue;
    }

    const headingOverlap = [...questionTokens].filter((t) => headingTokens.has(t));
    const bodyOverlap = [...questionTokens].filter((t) => bodyTokens.has(t));
    if (!headingOverlap.length && !bodyOverlap.length) {
      continue;
    }

    const score =
      3.0 * headingOverlap.length +
      bodyOverlap.length / (Math.sqrt(questionTokens.size) * Math.sqrt(bodyTokens.size));
    scored.push([score, heading, body]);
  }

  if (!scored.length) {
    return "";
  }

  scored.sort((a, b) => b[0] - a[0]);
  return scored[0][1]
    ? `${scored[0][1]}\n${scored[0][2]}`
    : scored[0][2];
}

/** Compose a concierge answer from the local hotel knowledge base. */
export function buildOfflineResponse(context, question) {
  const passages = retrieveContext(context, question);

  if (passages) {
    return (
      "Welcome to Sarova Hilltop Hotel. Here is what I can tell you:\n\n" +
      passages +
      "\n\nFor anything further, our reception is available on +254 708 101 604 " +
      "or reservations@sarovahilltop.com."
    );
  }

  return (
    "I do not have that specific detail in my hotel notes just yet. " +
    "Our reception team on +254 708 101 604 will be glad to help, and I " +
    "can also arrange a dining recommendation, an airport transfer, or a " +
    "day trip to Nairobi National Park."
  );
}
