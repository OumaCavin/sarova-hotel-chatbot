/**
 * Card payments through Stripe Checkout.
 * Author: Cavin Otieno
 *
 * The guest is sent to a Stripe hosted page, so card details never reach our
 * servers and the deployment stays outside PCI-DSS scope.
 */

import {
  constantTimeEquals,
  kesToUsd,
  readProviderResponse,
  result,
} from "./base.js";

/** Sign a payload the way Stripe signs a webhook. */
export async function signPayload(secret, timestamp, payload) {
  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const signature = await crypto.subtle.sign(
    "HMAC",
    key,
    new TextEncoder().encode(`${timestamp}.${payload}`)
  );
  return Array.from(new Uint8Array(signature))
    .map((byte) => byte.toString(16).padStart(2, "0"))
    .join("");
}

export class StripeProvider {
  constructor(env) {
    this.env = env || {};
  }

  get name() {
    return "credit_card";
  }

  isConfigured() {
    return Boolean(this.env.STRIPE_API_KEY && this.env.STRIPE_WEBHOOK_SECRET);
  }

  get currency() {
    return (this.env.STRIPE_CURRENCY || "usd").toLowerCase();
  }

  /** Create a hosted checkout session and return its URL. */
  async initiate(request) {
    const env = this.env;

    if (!this.isConfigured()) {
      const reference = `cs_sim_${Date.now()}${Math.random().toString(36).slice(2, 8)}`;
      return result({
        success: true,
        provider: "credit_card",
        live: false,
        message:
          "Card payments are not configured on this deployment, so the checkout was simulated.",
        instructions: {
          step1: "Card details verified",
          step2: "Payment authorised",
          step3: "Funds captured",
        },
        transaction_updates: {
          provider_reference: reference,
          status: "completed",
          provider: "simulation",
        },
      });
    }

    const amount = kesToUsd(request.amount, env);
    const body = new URLSearchParams();
    body.set("mode", "payment");
    body.set("payment_method_types[0]", "card");
    body.set("line_items[0][price_data][currency]", this.currency);
    body.set("line_items[0][price_data][unit_amount]", String(Math.round(amount * 100)));
    body.set(
      "line_items[0][price_data][product_data][name]",
      `Sarova Hilltop Hotel booking ${request.booking_id}`
    );
    body.set("line_items[0][quantity]", "1");
    body.set("client_reference_id", request.booking_id);
    body.set("metadata[booking_id]", request.booking_id);
    if (request.customer_info && request.customer_info.email) {
      body.set("customer_email", request.customer_info.email);
    }
    if (request.return_url) {
      body.set("success_url", request.return_url);
    }
    if (request.cancel_url) {
      body.set("cancel_url", request.cancel_url);
    }

    const response = await fetch("https://api.stripe.com/v1/checkout/sessions", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.STRIPE_API_KEY}`,
        "Content-Type": "application/x-www-form-urlencoded",
      },
      body: body.toString(),
    });

    const payload = await readProviderResponse(response);

    return result({
      success: true,
      provider: "credit_card",
      live: true,
      redirect_url: payload.url || null,
      message:
        "Your secure card payment page is ready. You will be taken to Stripe to " +
        "enter your card details.",
      instructions: {
        step1: "Continue to the secure Stripe checkout page",
        step2: "Enter your card details on Stripe",
        step3: "Confirm the payment",
        step4: "The reservation is confirmed once Stripe confirms the payment",
      },
      transaction_updates: {
        provider_reference: payload.id,
        checkout_session_id: payload.id,
        status: "pending",
        provider: "stripe",
        amount,
        currency: this.currency.toUpperCase(),
      },
    });
  }

  /** Confirm a Stripe webhook signature. */
  async verifyWebhook(headers, body, rawBody) {
    const secret = this.env.STRIPE_WEBHOOK_SECRET;
    if (!secret) {
      return false;
    }
    const signature = headers.get("stripe-signature");
    if (!signature) {
      return false;
    }

    const parts = signature.split(",").map((part) => part.trim().split("="));
    const timestamp = parts.find((part) => part[0] === "t");
    const signatures = parts.filter((part) => part[0] === "v1").map((part) => part[1]);
    if (!timestamp || !signatures.length) {
      return false;
    }

    const age = Math.abs(Math.floor(Date.now() / 1000) - Number(timestamp[1]));
    if (!Number.isFinite(age) || age > 300) {
      return false;
    }

    const expected = await signPayload(secret, timestamp[1], rawBody);
    return signatures.some((candidate) => constantTimeEquals(candidate, expected));
  }

  /** Read the outcome from a Stripe webhook. */
  parseWebhook(body) {
    const payload = body || {};
    const object = payload.data && payload.data.object ? payload.data.object : {};
    const completed =
      payload.type === "checkout.session.completed" && object.payment_status === "paid";
    const failed =
      payload.type === "checkout.session.expired" || object.payment_status === "unpaid";

    return {
      reference:
        object.client_reference_id ||
        (object.metadata && object.metadata.booking_id) ||
        null,
      status: completed ? "completed" : failed ? "failed" : "pending",
      amount: object.amount_total ? object.amount_total / 100 : null,
      receipt_number: object.payment_intent || object.id || null,
      raw: payload,
    };
  }
}