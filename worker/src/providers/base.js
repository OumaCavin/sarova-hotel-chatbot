/**
 * Shared building blocks for the payment providers.
 * Author: Cavin Otieno
 *
 * The interface mirrors scripts/providers/base.py so the Flask application and
 * the Cloudflare Worker behave identically. The specification lives in
 * docs/PAYMENTS.md.
 */

/** Encode a string as base64, safe for non Latin-1 input. */
export function base64(input) {
  const bytes = new TextEncoder().encode(input);
  let binary = "";
  for (const byte of bytes) {
    binary += String.fromCharCode(byte);
  }
  return btoa(binary);
}

/** Build an HTTP basic authorization header value. */
export function basicAuth(username, password) {
  return "Basic " + base64(`${username}:${password}`);
}

/** Compare two strings without leaking their contents through timing. */
export function constantTimeEquals(a, b) {
  if (a.length !== b.length) {
    return false;
  }
  let difference = 0;
  for (let i = 0; i < a.length; i += 1) {
    difference |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return difference === 0;
}

/** The Daraja timestamp, which is Nairobi local time as YYYYMMDDHHmmss. */
export function darajaTimestamp(date = new Date()) {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Africa/Nairobi",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  }).formatToParts(date);

  const get = (type) => parts.find((part) => part.type === type).value;
  let hour = get("hour");
  if (hour === "24") {
    hour = "00";
  }
  return `${get("year")}${get("month")}${get("day")}${hour}${get("minute")}${get("second")}`;
}

/** Normalise a Kenyan phone number into the 2547XXXXXXXX form. */
export function normalisePhone(phone) {
  const digits = String(phone || "").replace(/[^0-9]/g, "");
  if (digits.startsWith("254")) {
    return digits;
  }
  if (digits.startsWith("0")) {
    return `254${digits.slice(1)}`;
  }
  if (digits.startsWith("7") || digits.startsWith("1")) {
    return `254${digits}`;
  }
  return digits;
}

/** The rate used to convert Kenyan shillings into the provider currency. */
export function kesToUsd(amount, env) {
  const rate = Number((env && env.PAYMENT_FX_RATE_KES_TO_USD) || 0.0077);
  return Math.round(Number(amount) * rate * 100) / 100;
}

/** Round an amount to two decimal places. */
export function toAmount(value) {
  return Math.round(Number(value) * 100) / 100;
}

/** Build a provider result. */
export function result(fields) {
  return {
    success: false,
    error: null,
    message: "",
    instructions: {},
    redirect_url: null,
    provider: "simulation",
    live: false,
    transaction_updates: {},
    ...fields,
  };
}

/** Read JSON from a response and surface the error text when it fails. */
export async function readProviderResponse(response) {
  const text = await response.text();
  let payload = {};
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch (err) {
      payload = { message: text.slice(0, 200) };
    }
  }
  if (!response.ok) {
    const detail =
      payload.message ||
      payload.error_description ||
      payload.error ||
      `the provider returned ${response.status}`;
    const failure = new Error(detail);
    failure.payload = payload;
    throw failure;
  }
  return payload;
}