/**
 * Sarova Hilltop Hotel virtual concierge - Cloudflare Worker.
 * Author: Cavin Otieno
 *
 * The Worker serves the static concierge interface and implements the whole
 * public API, so the edge deployment behaves exactly like the Flask
 * deployment: the concierge answers from the hotel knowledge base, guests can
 * book a room and pay with M-Pesa, card, PayPal or bank transfer, and the
 * analytics dashboard reports on the traffic.
 */

import { json, error, preflight, readJson } from "./responses.js";
import { Store } from "./store.js";
import {
  analyzeSentiment,
  buildOfflineResponse,
  detectLanguage,
} from "./knowledge.js";
import {
  ROOMS,
  checkAvailability,
  createBooking,
  cancelBooking,
} from "./rooms.js";
import {
  PAYMENT_METHODS,
  initiatePayment,
  checkMpesaStatus,
  executePaypal,
  refundTransaction,
} from "./payments.js";
import { getProvider } from "./providers/index.js";

const HOTEL_NAME = "Sarova Hilltop Hotel";
const HOTEL_PHONE = "+254 708 101 604";
const HOTEL_EMAIL = "reservations@sarovahilltop.com";
const BOOKING_KEY = "booking:";
const TRANSACTION_KEY = "txn:";
const ANALYTICS_KEY = "analytics:";
const HISTORY_KEY = "history:";
const MAX_UPLOAD_BYTES = 5 * 1024 * 1024;
const ALLOWED_UPLOAD_EXTENSIONS = ["png", "jpg", "jpeg", "gif", "pdf", "doc", "docx"];

let knowledgeCache = null;

/** Load the hotel knowledge base from the deployed static assets. */
async function loadKnowledge(env) {
  if (knowledgeCache !== null) {
    return knowledgeCache;
  }
  const response = await env.ASSETS.fetch(new Request("https://assets.local/data/Sarova-Hotel.txt"));
  if (!response.ok) {
    knowledgeCache = "";
    return knowledgeCache;
  }
  knowledgeCache = await response.text();
  return knowledgeCache;
}

/** Resolve or create the session identifier for the guest. */
function sessionId(request) {
  const header = request.headers.get("Cookie") || "";
  const match = /sarova_session=([^;]+)/.exec(header);
  if (match) {
    return match[1];
  }
  return `sess_${Math.random().toString(36).slice(2, 12)}${Date.now().toString(36)}`;
}

function sessionCookie(id) {
  return `sarova_session=${id}; Path=/; Max-Age=86400; SameSite=Lax; HttpOnly`;
}

function isoDay(date) {
  return new Date(date).toISOString().slice(0, 10);
}

async function listBookings(store) {
  return store.list(BOOKING_KEY);
}

async function listTransactions(store) {
  return store.list(TRANSACTION_KEY);
}

async function listAnalytics(store) {
  return store.list(ANALYTICS_KEY);
}

/** Build the payload for the analytics dashboard. */
async function buildAnalytics(store) {
  const records = await listAnalytics(store);
  const now = new Date();
  const windowStart = new Date(now.getTime() - 30 * 86400000);

  const sentiment = {};
  const language = {};
  const queries = {};
  const trends = {};

  for (let i = 6; i >= 0; i -= 1) {
    const day = isoDay(now.getTime() - i * 86400000);
    trends[day] = { date: day, conversations: 0, messages: 0, escalations: 0 };
  }

  const sessions = new Set();

  for (const record of records) {
    if (new Date(record.created_at) < windowStart) {
      continue;
    }
    sessions.add(record.session_id);
    if (record.sentiment) {
      sentiment[record.sentiment] = (sentiment[record.sentiment] || 0) + 1;
    }
    if (record.language) {
      language[record.language] = (language[record.language] || 0) + 1;
    }
    if (record.query) {
      queries[record.query] = (queries[record.query] || 0) + 1;
    }
    const day = isoDay(record.created_at);
    if (trends[day]) {
      trends[day].conversations += 1;
      trends[day].messages += 2;
      if (record.sentiment === "escalate") {
        trends[day].escalations += 1;
      }
    }
  }

  const topQueries = Object.entries(queries)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 10)
    .map(([query, count]) => ({ query, count }));

  return {
    summary: {
      total_sessions: sessions.size,
      total_messages: records.length * 2,
      total_conversations: records.length,
      escalation_count: sentiment.escalate || 0,
    },
    sentiment_breakdown: sentiment,
    language_breakdown: language,
    top_queries: topQueries,
    daily_trends: Object.values(trends),
    generated_at: now.toISOString(),
  };
}

/**
 * Apply a provider callback to the stored transaction.
 *
 * The provider reference recorded when the payment started is what the
 * callback reports back, so it is used to find the transaction.
 */
async function applyWebhook(store, event) {
  const transactions = await listTransactions(store);
  const record = transactions.find(
    (txn) =>
      txn.provider_reference === event.reference ||
      txn.checkout_request_id === event.reference ||
      txn.checkout_session_id === event.reference ||
      txn.paypal_order_id === event.reference ||
      txn.transaction_id === event.reference
  );

  if (!record) {
    return { matched: false };
  }

  record.status = event.status;
  if (event.receipt_number) {
    record.receipt_number = event.receipt_number;
  }
  if (event.amount) {
    record.paid_amount = event.amount;
  }
  record.updated_at = new Date().toISOString();
  await store.put(`${TRANSACTION_KEY}${record.transaction_id}`, record);

  // A completed payment marks the reservation as paid.
  if (record.status === "completed" && record.booking_id) {
    const booking = await store.get(`${BOOKING_KEY}${record.booking_id}`);
    if (booking) {
      booking.payment_status = "paid";
      await store.put(`${BOOKING_KEY}${record.booking_id}`, booking);
    }
  }

  return { matched: true, transaction_id: record.transaction_id, status: record.status };
}

/** Route an API request. */
async function handleApi(request, env, url) {
  const store = new Store(env);
  const path = url.pathname;
  const method = request.method;

  // ---- Health ----
  if (path === "/health" && method === "GET") {
    return json({
      status: "healthy",
      hotel: HOTEL_NAME,
      timestamp: new Date().toISOString(),
      runtime: "cloudflare-workers",
      services: {
        openai: "knowledge_base",
        response_mode: "knowledge_base",
        rate_limiting: "enabled",
        notifications: "disabled",
        analytics: "enabled",
        booking: "enabled",
        payments: "enabled",
        storage: store.kv ? "workers-kv" : "memory",
      },
      payment_methods: Object.fromEntries(
        Object.entries(PAYMENT_METHODS).map(([key, method]) => [
          key,
          { name: method.name, status: "active" },
        ])
      ),
      context_files: {
        "pdf_text.txt": false,
        "website_text.txt": false,
        "Sarova-Hotel.txt": true,
      },
    });
  }

  // ---- Concierge ----
  if (path === "/chatbot" && method === "POST") {
    const payload = await readJson(request);
    if (payload === null) {
      return error("Invalid JSON body", 400);
    }
    const question = String(payload.question || "").trim();
    if (!question) {
      return error("Please enter a question", 400);
    }

    const sentiment = analyzeSentiment(question);
    const language = detectLanguage(question);
    const context = await loadKnowledge(env);
    const response = buildOfflineResponse(context, question);

    const escalation = sentiment === "escalate";
    const escalationMessage = escalation
      ? `I understand your concern. Let me connect you with our guest relations manager. Please call ${HOTEL_PHONE} or stay on the line.`
      : null;

    const id = sessionId(request);
    const record = {
      session_id: id,
      query: question,
      response,
      sentiment,
      language,
      created_at: new Date().toISOString(),
    };
    await store.put(`${ANALYTICS_KEY}${Date.now()}:${Math.random().toString(36).slice(2, 8)}`, record);
    await store.put(
      `${HISTORY_KEY}${id}:${Date.now()}`,
      { role: "user", content: question, sentiment, language, created_at: record.created_at }
    );
    await store.put(
      `${HISTORY_KEY}${id}:${Date.now() + 1}`,
      { role: "assistant", content: response, sentiment: null, language, created_at: record.created_at }
    );

    return json(
      {
        response,
        sentiment,
        language,
        escalation,
        escalationMessage,
        timestamp: record.created_at,
      },
      200,
      { "Set-Cookie": sessionCookie(id) }
    );
  }

  // ---- History ----
  if (path === "/history" && method === "GET") {
    const id = sessionId(request);
    const entries = await store.list(`${HISTORY_KEY}${id}:`);
    entries.sort((a, b) => (a.created_at < b.created_at ? -1 : 1));
    return json({ history: entries });
  }

  if (path === "/history/clear" && method === "POST") {
    const id = sessionId(request);
    const entries = await store.list(`${HISTORY_KEY}${id}:`);
    for (const entry of entries) {
      await store.delete(`${HISTORY_KEY}${id}:${entry.created_at}`);
    }
    return json({ success: true, message: "Conversation history cleared" });
  }

  // ---- File upload ----
  if (path === "/upload" && method === "POST") {
    const form = await request.formData().catch(() => null);
    if (!form) {
      return error("Invalid form data", 400);
    }
    const file = form.get("file");
    if (!file || typeof file === "string") {
      return error("No file selected", 400);
    }
    const name = file.name || "upload";
    const extension = name.includes(".") ? name.split(".").pop().toLowerCase() : "";
    if (!ALLOWED_UPLOAD_EXTENSIONS.includes(extension)) {
      return error("File type not allowed", 400);
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      return error("File too large. Maximum size is 5MB.", 400);
    }
    const stored = `${Date.now()}_${name.replace(/[^a-zA-Z0-9._-]/g, "_")}`;
    await store.put(`${ANALYTICS_KEY}upload:${stored}`, {
      session_id: sessionId(request),
      filename: stored,
      size: file.size,
      created_at: new Date().toISOString(),
    });
    return json({
      success: true,
      filename: stored,
      message: "File received. Our team will review and contact you shortly.",
    });
  }

  // ---- Analytics ----
  if (path === "/analytics/data" && method === "GET") {
    return json(await buildAnalytics(store));
  }

  // ---- Rooms ----
  if (path === "/api/rooms" && method === "GET") {
    return json({
      rooms: Object.entries(ROOMS).map(([key, room]) => ({ type: key, ...room })),
    });
  }

  if (path === "/api/availability" && method === "POST") {
    const payload = (await readJson(request)) || {};
    const checkIn = payload.check_in;
    const checkOut = payload.check_out;
    if (!checkIn || !checkOut) {
      return error("Check-in and check-out dates are required", 400);
    }
    const bookings = await listBookings(store);
    return json(checkAvailability(bookings, checkIn, checkOut, payload.room_type));
  }

  if (path === "/api/rooms/available" && method === "GET") {
    const checkIn = url.searchParams.get("check_in");
    const checkOut = url.searchParams.get("check_out");
    if (!checkIn || !checkOut) {
      return error("check_in and check_out dates are required", 400);
    }
    const bookings = await listBookings(store);
    const availability = checkAvailability(bookings, checkIn, checkOut);
    if (!availability.available) {
      return json({ success: false, error: availability.error || "No availability" });
    }
    return json({
      success: true,
      check_in: availability.check_in,
      check_out: availability.check_out,
      nights: availability.nights,
      rooms: availability.available_rooms,
      room_details: availability.available_rooms.map((room) => ({
        ...(ROOMS[room.type] || {}),
        type: room.type,
        available_units: room.available_units,
        estimated_total: room.estimated_total,
      })),
    });
  }

  // ---- Bookings ----
  if (path === "/api/bookings/instant" && method === "POST") {
    const payload = (await readJson(request)) || {};
    if (!payload.payment_method) {
      return error("Missing required field: payment_method", 400);
    }
    if (!PAYMENT_METHODS[payload.payment_method]) {
      return error("Invalid payment method", 400);
    }
    const bookings = await listBookings(store);
    const result = createBooking(bookings, payload);
    if (!result.success) {
      return json(result, 400);
    }
    const booking = result.booking;
    booking.status = "confirmed";
    await store.put(`${BOOKING_KEY}${booking.id}`, booking);

    const payment = await initiatePayment(
      payload.payment_method,
      {
        booking_id: booking.id,
        amount: booking.total_price,
        payment_details: payload.payment_details || {},
        customer_info: {
          name: booking.guest_name,
          email: booking.email,
          phone: booking.phone,
        },
        booking_reference: booking.confirmation_code,
        return_url: `${url.origin}/?payment=success&booking=${booking.id}`,
        cancel_url: `${url.origin}/?payment=cancelled&booking=${booking.id}`,
      },
      env
    );

    if (payment.success) {
      payment.record.booking_id = booking.id;
      await store.put(`${TRANSACTION_KEY}${payment.record.transaction_id}`, payment.record);
      booking.payment_status = payment.record.status;
      await store.put(`${BOOKING_KEY}${booking.id}`, booking);
    }

    return json(
      {
        ...result,
        payment: payment.success
          ? {
              transaction_id: payment.transaction_id,
              provider: payment.provider,
              live: payment.live,
              status: payment.record.status,
              redirect_url: payment.redirect_url,
              message: payment.message,
              instructions: payment.instructions,
            }
          : { error: payment.error },
      },
      201
    );
  }

  if (path === "/api/bookings" && method === "POST") {
    const payload = (await readJson(request)) || {};
    const bookings = await listBookings(store);
    const result = createBooking(bookings, payload);
    if (!result.success) {
      return json(result, 400);
    }
    await store.put(`${BOOKING_KEY}${result.booking.id}`, result.booking);
    return json(result, 201);
  }

  const bookingMatch = /^\/api\/bookings\/([^/]+)(\/cancel)?$/.exec(path);
  if (bookingMatch) {
    const bookingId = decodeURIComponent(bookingMatch[1]);
    const isCancel = Boolean(bookingMatch[2]);
    const booking = await store.get(`${BOOKING_KEY}${bookingId}`);

    if (isCancel && method === "POST") {
      const payload = (await readJson(request)) || {};
      if (!payload.email) {
        return error("Email is required", 400);
      }
      const result = cancelBooking(booking, payload.email);
      if (!result.success) {
        return json(result, 400);
      }
      await store.put(`${BOOKING_KEY}${bookingId}`, booking);
      return json(result);
    }

    if (!isCancel && method === "GET") {
      if (!booking) {
        return error("Booking not found", 404);
      }
      return json({ booking });
    }
  }

  // ---- Payments ----
  if (path === "/api/payments/methods" && method === "GET") {
    return json({ payment_methods: PAYMENT_METHODS });
  }

  if (path === "/api/payments/initiate" && method === "POST") {
    const payload = (await readJson(request)) || {};
    const result = await initiatePayment(
      payload.payment_method,
      {
        ...payload,
        booking_reference: payload.booking_reference || payload.booking_id,
        return_url:
          payload.return_url ||
          `${url.origin}/?payment=success&booking=${payload.booking_id || ""}`,
        cancel_url:
          payload.cancel_url ||
          `${url.origin}/?payment=cancelled&booking=${payload.booking_id || ""}`,
      },
      env
    );
    if (!result.success) {
      return json(result, 400);
    }
    await store.put(`${TRANSACTION_KEY}${result.record.transaction_id}`, result.record);
    return json({
      success: true,
      transaction_id: result.transaction_id,
      message: result.message,
      instructions: result.instructions,
      redirect_url: result.redirect_url,
      provider: result.provider,
      live: result.live,
    });
  }

  if (path === "/api/payments/mpesa/status" && method === "POST") {
    const payload = (await readJson(request)) || {};
    const checkoutRequestId = payload.checkout_request_id;
    if (!checkoutRequestId) {
      return error("checkout_request_id is required", 400);
    }
    const transactions = await listTransactions(store);
    const record = transactions.find(
      (txn) => txn.checkout_request_id === checkoutRequestId
    );
    const result = checkMpesaStatus(record, checkoutRequestId);
    return json(result);
  }

  if (path === "/api/payments/paypal/execute" && method === "POST") {
    const payload = (await readJson(request)) || {};
    const orderId = payload.paypal_order_id;
    const payerId = payload.payer_id;
    if (!orderId || !payerId) {
      return error("paypal_order_id and payer_id are required", 400);
    }
    const transactions = await listTransactions(store);
    const record = transactions.find((txn) => txn.paypal_order_id === orderId);
    const result = executePaypal(record, orderId, payerId);
    if (result.success) {
      await store.put(`${TRANSACTION_KEY}${record.transaction_id}`, record);
    }
    return json(result);
  }

  if (path === "/api/payments/refund" && method === "POST") {
    const payload = (await readJson(request)) || {};
    const transaction = await store.get(`${TRANSACTION_KEY}${payload.transaction_id}`);
    const result = refundTransaction(transaction, payload.reason);
    if (!result.success) {
      return json(result, 400);
    }
    await store.put(`${TRANSACTION_KEY}${transaction.transaction_id}`, transaction);
    return json(result);
  }

  // Provider callbacks. Each provider verifies its own signature before the
  // transaction is touched.
  if (path.startsWith("/api/payments/webhook/") && method === "POST") {
    const providerName = path.slice("/api/payments/webhook/".length);
    const provider = getProvider(providerName, env);
    if (!provider) {
      return error("Unknown payment provider", 404);
    }

    const rawBody = await request.text();
    let body = {};
    try {
      body = rawBody ? JSON.parse(rawBody) : {};
    } catch (err) {
      return error("Invalid JSON body", 400);
    }

    let verified = false;
    try {
      verified = await provider.verifyWebhook(request.headers, body, rawBody);
    } catch (err) {
      console.error("Webhook verification failed:", err && err.message);
      verified = false;
    }
    if (!verified) {
      return error("The callback could not be verified", 400);
    }

    const event = provider.parseWebhook(body);
    const applied = await applyWebhook(store, event);
    if (!applied.matched) {
      return error("No transaction matches this callback", 400);
    }
    return json({
      received: true,
      provider: providerName,
      matched: true,
      status: applied.status || event.status,
    });
  }

  const transactionMatch = /^\/api\/payments\/transaction\/([^/]+)$/.exec(path);
  if (transactionMatch && method === "GET") {
    const transaction = await store.get(
      `${TRANSACTION_KEY}${decodeURIComponent(transactionMatch[1])}`
    );
    if (!transaction) {
      return error("Transaction not found", 404);
    }
    return json({ transaction });
  }

  const bookingPaymentMatch = /^\/api\/payments\/booking\/([^/]+)$/.exec(path);
  if (bookingPaymentMatch && method === "GET") {
    const transactions = await listTransactions(store);
    const bookingId = decodeURIComponent(bookingPaymentMatch[1]);
    const transaction = transactions.find((txn) => txn.booking_id === bookingId);
    return json({ payment: transaction || null, booking_id: bookingId });
  }

  return error("Not found", 404);
}

export default {
  async fetch(request, env, ctx) {
    if (request.method === "OPTIONS") {
      return preflight();
    }

    const url = new URL(request.url);

    const isApi =
      url.pathname.startsWith("/api/") ||
      url.pathname === "/health" ||
      url.pathname === "/chatbot" ||
      url.pathname === "/history" ||
      url.pathname === "/history/clear" ||
      url.pathname === "/upload" ||
      url.pathname === "/analytics/data";

    if (isApi) {
      try {
        return await handleApi(request, env, url);
      } catch (err) {
        return error("Internal server error: " + (err && err.message), 500);
      }
    }

    // Everything else is served from the uploaded static assets.
    return env.ASSETS.fetch(request);
  },
};
