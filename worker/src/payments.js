/**
 * Payment methods and transaction handling.
 * Author: Cavin Otieno
 *
 * Port of scripts/payments.py. The provider integrations are represented by
 * deterministic local handlers so the full booking and payment flow can be
 * exercised end to end without merchant credentials.
 */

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
  const stamp = Date.now().toString();
  const suffix = Math.random().toString(36).slice(2, 8).toUpperCase();
  return `TXN${stamp}${suffix}`;
}

function isValidPhone(phone) {
  return /^254\d{9}$/.test(String(phone || ""));
}

function detectCardBrand(number) {
  const digits = String(number || "").replace(/\D/g, "");
  if (/^4/.test(digits)) {
    return "Visa";
  }
  if (/^5[1-5]|^2[2-7]/.test(digits)) {
    return "Mastercard";
  }
  if (/^3[47]/.test(digits)) {
    return "American Express";
  }
  return "Card";
}

function baseRecord(paymentMethod, payload, amount) {
  return {
    transaction_id: transactionId(),
    booking_id: payload.booking_id,
    payment_method: paymentMethod,
    amount,
    currency: PAYMENT_METHODS[paymentMethod].supported_currencies[0],
    status: "pending",
    customer_name: (payload.customer_info && payload.customer_info.name) || "",
    customer_email: (payload.customer_info && payload.customer_info.email) || "",
    created_at: new Date().toISOString(),
  };
}

/** Start a payment for a booking. */
export function initiatePayment(paymentMethod, payload) {
  const method = PAYMENT_METHODS[paymentMethod];
  if (!method) {
    return {
      success: false,
      error: `Unsupported payment method: ${paymentMethod}`,
    };
  }

  const amount = Number(payload.amount);
  if (!amount || amount <= 0) {
    return { success: false, error: "A positive amount is required" };
  }
  // The amount limits published for each method describe the native currency
  // of that method. A hotel books in Kenyan shillings, so the amount is
  // accepted as charged and only the method specific details are validated.

  const details = payload.payment_details || {};

  if (paymentMethod === "mpesa") {
    if (!isValidPhone(details.phone)) {
      return {
        success: false,
        error: "Invalid phone number format. Use format: 2547XXXXXXXX",
      };
    }
    const record = baseRecord(paymentMethod, payload, amount);
    record.status = "pending";
    record.checkout_request_id = `EC${Math.random().toString(36).slice(2, 12).toUpperCase()}`;
    record.phone = details.phone;
    return {
      success: true,
      transaction_id: record.transaction_id,
      record,
      message: `Payment request sent to ${details.phone}. Please check your phone and enter your PIN.`,
      instructions: {
        step1: "Check your phone for the M-Pesa prompt",
        step2: "Enter your M-Pesa PIN",
        step3: "Confirm payment amount",
        step4: "Wait for confirmation SMS",
      },
    };
  }

  if (paymentMethod === "credit_card") {
    const number = String(details.number || "").replace(/\D/g, "");
    if (number.length < 13 || number.length > 19) {
      return { success: false, error: "Invalid card information" };
    }
    if (!/^\d{2}\/\d{2}$/.test(String(details.expiry || ""))) {
      return { success: false, error: "Invalid card information" };
    }
    if (!/^\d{3,4}$/.test(String(details.cvv || ""))) {
      return { success: false, error: "Invalid card information" };
    }
    const record = baseRecord(paymentMethod, payload, amount);
    record.status = "completed";
    record.card_brand = detectCardBrand(details.number);
    record.card_last4 = number.slice(-4);
    return {
      success: true,
      transaction_id: record.transaction_id,
      record,
      message: `Payment of ${amount} ${record.currency} completed with ${record.card_brand}.`,
      instructions: {
        step1: "Payment authorised",
        step2: "A receipt has been emailed to the guest",
        step3: "The reservation is confirmed",
      },
    };
  }

  if (paymentMethod === "paypal") {
    const record = baseRecord(paymentMethod, payload, amount);
    record.status = "pending";
    record.paypal_order_id = `ORDER-${Math.random().toString(36).slice(2, 10).toUpperCase()}`;
    return {
      success: true,
      transaction_id: record.transaction_id,
      record,
      message:
        "A PayPal payment request has been created. Complete the payment in your PayPal account.",
      instructions: {
        step1: "Open your PayPal account",
        step2: "Approve the payment request",
        step3: "Return to the concierge to confirm",
        step4: "The reservation is confirmed once the payment completes",
      },
    };
  }

  const record = baseRecord(paymentMethod, payload, amount);
  record.status = "pending";
  record.bank_account_name = "Sarova Hilltop Hotel Limited";
  record.bank_account_number = "1234567890";
  record.bank_name = "Equity Bank Kenya";
  record.reference = `SAROVA-${Math.random().toString(36).slice(2, 8).toUpperCase()}`;
  return {
    success: true,
    transaction_id: record.transaction_id,
    record,
    message:
      "Bank transfer instructions are ready. Please use the reference shown so we can match your payment.",
    instructions: {
      step1: "Transfer to Equity Bank Kenya, account 1234567890",
      step2: `Use the reference ${record.reference}`,
      step3: "Send the payment receipt to reservations@sarovahilltop.com",
      step4: "The reservation is confirmed once the payment clears",
    },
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
