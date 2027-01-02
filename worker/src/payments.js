/**
 * Payment transactions and the provider dispatch.
 * Author: Cavin Otieno
 *
 * The transaction record and the provider calls are separated on purpose. This
 * module owns the transaction lifecycle, while worker/src/providers owns the
 * conversation with Safaricom, Stripe, PayPal and the bank.
 */

import { getProvider } from "./providers/index.js";
import { toAmount } from "./providers/base.js";

export const PAYMENT_METHODS = {
  mpesa: {
    id: "mpesa",
    name: "M-Pesa",
    description: "Pay securely using Safaricom M-Pesa mobile money",
    icon: "phone_android",
    supported_currencies: ["KES"],
    min_amount: 100,
    max_amount: 150000,
    processing_time: "Instant",
    fees: "No additional fees",
  },
  credit_card: {
    id: "credit_card",
    name: "Credit/Debit Card",
    description: "Pay with Visa, Mastercard, or American Express",
    icon: "credit_card",
    supported_currencies: ["USD", "EUR", "GBP"],
    min_amount: 5,
    max_amount: 10000,
    processing_time: "Instant",
    fees: "2.9% + $0.30 transaction fee",
  },
  paypal: {
    id: "paypal",
    name: "PayPal",
    description: "Pay securely with your PayPal account",
    icon: "account_balance_wallet",
    supported_currencies: ["USD", "EUR", "GBP"],
    min_amount: 5,
    max_amount: 10000,
    processing_time: "Instant",
    fees: "3.5% transaction fee",
  },
  bank_transfer: {
    id: "bank_transfer",
    name: "Bank Transfer",
    description: "Direct bank transfer to our account",
    icon: "account_balance",
    supported_currencies: ["USD", "EUR", "GBP", "KES"],
    min_amount: 50,
    max_amount: 100000,
    processing_time: "1-3 business days",
    fees: "Varies by bank",
  },
};

function transactionId() {
  return `TXN${Date.now()}${Math.random().toString(36).slice(2, 8).toUpperCase()}`;
}

/**
 * Start a payment for a booking.
 *
 * The provider is called for real whenever its credentials are configured.
 * Without credentials the provider returns a clearly labelled simulation, so
 * the booking flow still works on a fresh deployment.
 */
export async function initiatePayment(paymentMethod, payload, env = {}) {
  const provider = getProvider(paymentMethod, env);
  if (!provider) {
    return {
      success: false,
      error: `Unsupported payment method: ${paymentMethod}`,
    };
  }

  const amount = toAmount(payload.amount);
  const request = {
    booking_id: payload.booking_id,
    amount,
    currency: "KES",
    payment_details: payload.payment_details || {},
    customer_info: payload.customer_info || {},
    return_url: payload.return_url || "",
    cancel_url: payload.cancel_url || "",
    booking_reference: payload.booking_reference || payload.booking_id,
  };

  let outcome;
  try {
    outcome = await provider.initiate(request);
  } catch (error) {
    return {
      success: false,
      error: `The ${PAYMENT_METHODS[paymentMethod].name} provider could not be reached: ${error.message}`,
      provider: provider.name,
      live: true,
    };
  }

  if (!outcome.success) {
    return {
      success: false,
      error: outcome.error || "The payment could not be started",
      provider: outcome.provider,
      live: outcome.live,
    };
  }

  const record = {
    transaction_id: transactionId(),
    booking_id: payload.booking_id,
    payment_method: paymentMethod,
    amount,
    currency: "KES",
    status: "pending",
    customer_name: (payload.customer_info && payload.customer_info.name) || "",
    customer_email: (payload.customer_info && payload.customer_info.email) || "",
    provider: outcome.provider,
    live: outcome.live,
    created_at: new Date().toISOString(),
    ...outcome.transaction_updates,
  };

  return {
    success: true,
    transaction_id: record.transaction_id,
    record,
    message: outcome.message,
    instructions: outcome.instructions,
    redirect_url: outcome.redirect_url,
    provider: outcome.provider,
    live: outcome.live,
  };
}

/** Report the status of an M-Pesa STK push. */
export function checkMpesaStatus(record, checkoutRequestId) {
  if (!record) {
    return { success: false, error: "Transaction not found" };
  }
  return {
    success: true,
    transaction_id: record.transaction_id,
    checkout_request_id: checkoutRequestId,
    status: record.status,
    amount: record.amount,
    phone: record.phone,
    provider: record.provider || "mpesa",
    live: Boolean(record.live),
    message:
      record.status === "completed"
        ? "Payment received. The reservation is confirmed."
        : "Waiting for the guest to confirm the payment on their phone.",
  };
}

/** Complete a PayPal payment. */
export function executePaypal(record, paypalOrderId, payerId) {
  if (!record) {
    return { success: false, error: "Transaction not found" };
  }
  record.status = "completed";
  record.paypal_order_id = paypalOrderId;
  record.payer_id = payerId;
  record.completed_at = new Date().toISOString();
  return {
    success: true,
    transaction_id: record.transaction_id,
    status: record.status,
    provider: record.provider || "paypal",
    live: Boolean(record.live),
    message: "PayPal payment completed. The reservation is confirmed.",
  };
}

/** Refund a completed transaction. */
export function refundTransaction(record, reason) {
  if (!record) {
    return { success: false, error: "Transaction not found" };
  }
  if (record.status !== "completed") {
    return { success: false, error: "Can only refund completed payments" };
  }
  record.status = "refunded";
  record.refund_reason = reason || "";
  record.refunded_at = new Date().toISOString();
  return {
    success: true,
    transaction_id: record.transaction_id,
    amount: record.amount,
    status: record.status,
    message: `Refund of ${record.amount} ${record.currency} processed.`,
  };
}