/**
 * PayPal payments through the Orders API.
 * Author: Cavin Otieno
 */

import {
  basicAuth,
  kesToUsd,
  readProviderResponse,
  result,
  toAmount,
} from "./base.js";

export class PaypalProvider {
  constructor(env) {
    this.env = env || {};
  }

  get name() {
    return "paypal";
  }

  isConfigured() {
    return Boolean(this.env.PAYPAL_CLIENT_ID && this.env.PAYPAL_CLIENT_SECRET);
  }

  get baseUrl() {
    return this.env.PAYPAL_MODE === "live"
      ? "https://api-m.paypal.com"
      : "https://api-m.sandbox.paypal.com";
  }

  get currency() {
    return (this.env.PAYPAL_CURRENCY || "USD").toUpperCase();
  }

  /** Request an access token from PayPal. */
  async accessToken() {
    const env = this.env;
    const response = await fetch(`${this.baseUrl}/v1/oauth2/token`, {
      method: "POST",
      headers: {
        Authorization: basicAuth(env.PAYPAL_CLIENT_ID, env.PAYPAL_CLIENT_SECRET),
        "Content-Type": "application/x-www-form-urlencoded",
      },
      body: "grant_type=client_credentials",
    });
    const payload = await readProviderResponse(response);
    if (!payload.access_token) {
      throw new Error("PayPal did not return an access token");
    }
    return payload.access_token;
  }

  /** Create an order and return the approval link. */
  async initiate(request) {
    const env = this.env;

    if (!this.isConfigured()) {
      const reference = `ORDER-SIM-${Date.now()}`;
      return result({
        success: true,
        provider: "paypal",
        live: false,
        message:
          "PayPal is not configured on this deployment, so the order was simulated.",
        instructions: {
          step1: "Open your PayPal account",
          step2: "Approve the payment request",
          step3: "Return to the concierge to confirm",
          step4: "The reservation is confirmed once the payment completes",
        },
        transaction_updates: {
          provider_reference: reference,
          status: "pending",
          provider: "simulation",
        },
      });
    }

    const amount = toAmount(kesToUsd(request.amount, env));
    const token = await this.accessToken();

    const body = {
      intent: "CAPTURE",
      purchase_units: [
        {
          amount: {
            currency_code: this.currency,
            value: amount.toFixed(2),
          },
          description: `Sarova Hilltop Hotel booking ${request.booking_id}`,
          reference_id: request.booking_id,
        },
      ],
      application_context: {
        brand_name: "Sarova Hilltop Hotel",
        locale: "en-KE",
        user_action: "PAY_NOW",
        shipping_preference: "NO_SHIPPING",
      },
    };

    if (request.return_url) {
      body.application_context.return_url = request.return_url;
    }
    if (request.cancel_url) {
      body.application_context.cancel_url = request.cancel_url;
    }

    const response = await fetch(`${this.baseUrl}/v2/checkout/orders`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        Prefer: "return=representation",
      },
      body: JSON.stringify(body),
    });

    const payload = await readProviderResponse(response);
    const approve = (payload.links || []).find((link) => link.rel === "approve");

    return result({
      success: true,
      provider: "paypal",
      live: true,
      redirect_url: approve ? approve.href : null,
      message:
        "A PayPal payment request has been created. Complete the payment in your PayPal account.",
      instructions: {
        step1: "Continue to PayPal to approve the payment",
        step2: "Sign in to your PayPal account",
        step3: "Approve the payment",
        step4: "The reservation is confirmed once PayPal confirms the payment",
      },
      transaction_updates: {
        provider_reference: payload.id,
        paypal_order_id: payload.id,
        status: "pending",
        provider: "paypal",
        amount,
        currency: this.currency,
      },
    });
  }

  /** Capture an approved order so the money is taken. */
  async capture(reference) {
    const token = await this.accessToken();
    const response = await fetch(
      `${this.baseUrl}/v2/checkout/orders/${reference}/capture`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: "{}",
      }
    );
    const payload = await readProviderResponse(response);
    return {
      status: payload.status === "COMPLETED" ? "completed" : "pending",
      raw: payload,
    };
  }

  /** Confirm a PayPal webhook signature with PayPal itself. */
  async verifyWebhook(headers, body) {
    const env = this.env;
    if (!this.isConfigured()) {
      return false;
    }
    const required = [
      "transmission-id",
      "transmission-time",
      "transmission-sig",
      "auth_algo",
      "cert_url",
    ];
    for (const header of required) {
      if (!headers.get(header)) {
        return false;
      }
    }

    const token = await this.accessToken();
    const response = await fetch(
      `${this.baseUrl}/v1/notifications/verify-webhook-signature`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          auth_algo: headers.get("auth_algo"),
          cert_url: headers.get("cert_url"),
          transmission_id: headers.get("transmission-id"),
          transmission_sig: headers.get("transmission-sig"),
          transmission_time: headers.get("transmission-time"),
          webhook_id: body && body.id,
          webhook_event: body,
        }),
      }
    );

    const payload = await readProviderResponse(response);
    return payload.verification_status === "SUCCESS";
  }

  /** Read the outcome from a PayPal webhook. */
  parseWebhook(body) {
    const payload = body || {};
    const event = payload.event_type || "";
    const resource = payload.resource || {};
    const completed =
      event === "CHECKOUT.ORDER.APPROVED" || event === "PAYMENT.CAPTURE.COMPLETED";
    const failed = event === "PAYMENT.CAPTURE.DENIED" || event === "CHECKOUT.ORDER.VOIDED";
    const related =
      resource.supplementary_data &&
      resource.supplementary_data.related_ids &&
      resource.supplementary_data.related_ids.order_id;

    return {
      reference: resource.id || related || null,
      status: completed ? "completed" : failed ? "failed" : "pending",
      amount: resource.amount && resource.amount.value ? Number(resource.amount.value) : null,
      receipt_number: resource.id || null,
      raw: payload,
    };
  }
}