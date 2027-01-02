/**
 * Bank transfer payments.
 * Author: Cavin Otieno
 *
 * A transfer is confirmed by the reservations team or by a reconciliation
 * callback, so no external API is involved.
 */

import { constantTimeEquals, result } from "./base.js";

export class BankTransferProvider {
  constructor(env) {
    this.env = env || {};
  }

  get name() {
    return "bank_transfer";
  }

  isConfigured() {
    const env = this.env;
    return Boolean(env.BANK_NAME && env.BANK_ACCOUNT_NAME && env.BANK_ACCOUNT_NUMBER);
  }

  /** Build the reference the guest quotes with the transfer. */
  reference() {
    return `SAROVA-${Math.random().toString(36).slice(2, 8).toUpperCase()}`;
  }

  /** Return the bank details and the reference for the guest. */
  async initiate(request) {
    const env = this.env;
    const reference = this.reference();

    if (!this.isConfigured()) {
      return result({
        success: true,
        provider: "bank_transfer",
        live: false,
        message:
          "Bank details are not configured on this deployment, so the transfer was simulated.",
        instructions: {
          step1: "Transfer the amount using the reference below",
          step2: "Send the payment receipt to reservations@sarovahilltop.com",
          step3: "Our reservations team confirms the payment",
          step4: "The reservation is confirmed once the payment clears",
        },
        transaction_updates: {
          provider_reference: reference,
          status: "pending",
          provider: "simulation",
        },
      });
    }

    return result({
      success: true,
      provider: "bank_transfer",
      live: true,
      message:
        "Bank transfer instructions are ready. Please use the reference shown so we " +
        "can match your payment.",
      instructions: {
        step1: `Transfer to ${env.BANK_NAME}, account ${env.BANK_ACCOUNT_NUMBER}`,
        step2: `Quote the reference ${reference}`,
        step3: "Send the payment receipt to reservations@sarovahilltop.com",
        step4: "The reservation is confirmed once the payment clears",
      },
      transaction_updates: {
        provider_reference: reference,
        status: "pending",
        provider: "bank_transfer",
        bank_name: env.BANK_NAME,
        bank_account_name: env.BANK_ACCOUNT_NAME,
        bank_account_number: env.BANK_ACCOUNT_NUMBER,
        bank_swift_code: env.BANK_SWIFT_CODE || null,
      },
    });
  }

  /** Accept a reconciliation callback only with the shared secret. */
  verifyWebhook(headers, body) {
    const secret = this.env.BANK_WEBHOOK_SECRET;
    if (!secret) {
      return false;
    }
    const provided = headers.get("x-webhook-secret");
    if (!provided) {
      return false;
    }
    return constantTimeEquals(provided, secret);
  }

  /** Read the outcome from a reconciliation callback. */
  parseWebhook(body) {
    const payload = body || {};
    const status = String(payload.status || "").toLowerCase();
    const completed = status === "completed" || status === "paid" || status === "confirmed";
    const failed = status === "failed" || status === "reversed";

    return {
      reference: payload.reference || null,
      status: completed ? "completed" : failed ? "failed" : "pending",
      amount: Number(payload.amount) || null,
      receipt_number: payload.receipt_number || null,
      raw: payload,
    };
  }
}