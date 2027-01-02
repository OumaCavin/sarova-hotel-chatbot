/**
 * Tests for the Cloudflare Worker payment providers.
 * Author: Cavin Otieno
 *
 * The tests never touch the network. Every outbound call is replaced with a
 * stub that records the request and returns a canned response.
 */

import assert from "node:assert/strict";
import { afterEach, describe, it } from "node:test";

import {
  base64,
  constantTimeEquals,
  darajaTimestamp,
  kesToUsd,
  normalisePhone,
  toAmount,
} from "../src/providers/base.js";
import { MpesaProvider } from "../src/providers/mpesa.js";
import { StripeProvider, signPayload } from "../src/providers/stripe.js";
import { PaypalProvider } from "../src/providers/paypal.js";
import { BankTransferProvider } from "../src/providers/bank.js";
import { getProvider, PROVIDER_NAMES } from "../src/providers/index.js";

const realFetch = globalThis.fetch;

/** Replace fetch with a stub that replays the given responses. */
function stubFetch(responses) {
  const calls = [];
  let index = 0;
  globalThis.fetch = async (url, options = {}) => {
    calls.push({ url: String(url), options });
    const response = responses[index];
    index += 1;
    if (!response) {
      throw new Error(`unexpected request to ${url}`);
    }
    const body = typeof response.body === "string" ? response.body : JSON.stringify(response.body);
    return {
      ok: response.status === undefined || (response.status >= 200 && response.status < 300),
      status: response.status === undefined ? 200 : response.status,
      text: async () => body,
    };
  };
  return calls;
}

afterEach(() => {
  globalThis.fetch = realFetch;
});

const MPESA_ENV = {
  MPESA_CONSUMER_KEY: "consumer-key",
  MPESA_CONSUMER_SECRET: "consumer-secret",
  MPESA_SHORTCODE: "174379",
  MPESA_PASSKEY: "passkey",
  MPESA_CALLBACK_URL: "https://hotel.example/api/payments/webhook/mpesa",
};

const STRIPE_ENV = {
  STRIPE_API_KEY: "sk_test_key",
  STRIPE_WEBHOOK_SECRET: "whsec_test_secret",
};

const PAYPAL_ENV = {
  PAYPAL_CLIENT_ID: "client-id",
  PAYPAL_CLIENT_SECRET: "client-secret",
};

describe("shared helpers", () => {
  it("encodes base64 for basic authentication", () => {
    assert.equal(base64("key:secret"), "a2V5OnNlY3JldA==");
  });

  it("compares strings without an early exit", () => {
    assert.equal(constantTimeEquals("abc", "abc"), true);
    assert.equal(constantTimeEquals("abc", "abd"), false);
    assert.equal(constantTimeEquals("abc", "abcd"), false);
  });

  it("normalises Kenyan phone numbers", () => {
    assert.equal(normalisePhone("0712345678"), "254712345678");
    assert.equal(normalisePhone("254712345678"), "254712345678");
    assert.equal(normalisePhone("+254 712 345 678"), "254712345678");
  });

  it("converts shillings with the configured rate", () => {
    assert.equal(kesToUsd(10000, { PAYMENT_FX_RATE_KES_TO_USD: "0.01" }), 100);
    assert.equal(kesToUsd(10000, {}), 77);
  });

  it("rounds amounts to two decimals", () => {
    assert.equal(toAmount(123.456), 123.46);
  });

  it("builds the Daraja timestamp in Nairobi time", () => {
    const stamp = darajaTimestamp(new Date("2026-01-02T12:00:00Z"));
    assert.match(stamp, /^\d{14}$/);
    // Nairobi is three hours ahead of UTC.
    assert.equal(stamp, "20260102150000");
  });
});

describe("provider registry", () => {
  it("knows the four payment methods", () => {
    assert.deepEqual(PROVIDER_NAMES, ["mpesa", "credit_card", "paypal", "bank_transfer"]);
  });

  it("returns the right provider for each method", () => {
    assert.equal(getProvider("mpesa", {}).name, "mpesa");
    assert.equal(getProvider("credit_card", {}).name, "credit_card");
    assert.equal(getProvider("paypal", {}).name, "paypal");
    assert.equal(getProvider("bank_transfer", {}).name, "bank_transfer");
    assert.equal(getProvider("carrier_pigeon", {}), null);
  });

  it("resolves the webhook path names", () => {
    assert.equal(getProvider("stripe", {}).name, "credit_card");
    assert.equal(getProvider("bank", {}).name, "bank_transfer");
    assert.equal(getProvider("card", {}).name, "credit_card");
  });
});

describe("M-Pesa provider", () => {
  it("reports whether it is configured", () => {
    assert.equal(new MpesaProvider({}).isConfigured(), false);
    assert.equal(new MpesaProvider(MPESA_ENV).isConfigured(), true);
  });

  it("builds the encrypted password from the shortcode, passkey and stamp", () => {
    const provider = new MpesaProvider(MPESA_ENV);
    assert.equal(
      provider.buildPassword("20260102150000"),
      base64("174379passkey20260102150000")
    );
  });

  it("requests a token and sends the STK push when configured", async () => {
    const calls = stubFetch([
      { body: { access_token: "daraja-token", expires_in: "3599" } },
      {
        body: {
          CheckoutRequestID: "ws_CO_123",
          MerchantRequestID: "MR_123",
          ResultCode: 0,
          CustomerMessage: "Success",
        },
      },
    ]);

    const provider = new MpesaProvider(MPESA_ENV);
    const outcome = await provider.initiate({
      booking_id: "BK1",
      amount: 45000,
      payment_details: { phone: "0712345678" },
      customer_info: {},
    });

    assert.equal(outcome.success, true);
    assert.equal(outcome.live, true);
    assert.equal(outcome.provider, "mpesa");
    assert.equal(outcome.transaction_updates.provider_reference, "ws_CO_123");
    assert.equal(calls.length, 2);
    assert.match(calls[0].url, /oauth\/v1\/generate\?grant_type=client_credentials/);
    assert.match(calls[1].url, /stkpush\/v1\/processrequest/);

    const body = JSON.parse(calls[1].options.body);
    assert.equal(body.BusinessShortCode, "174379");
    assert.equal(body.Amount, 45000);
    assert.equal(body.PhoneNumber, "254712345678");
    assert.equal(body.TransactionType, "CustomerPayBillOnline");
    assert.equal(body.CallBackURL, MPESA_ENV.MPESA_CALLBACK_URL);
    assert.equal(body.Password, base64("174379passkey" + body.Timestamp));
  });

  it("falls back to a labelled simulation without credentials", async () => {
    const provider = new MpesaProvider({});
    const outcome = await provider.initiate({
      booking_id: "BK1",
      amount: 45000,
      payment_details: { phone: "254712345678" },
    });
    assert.equal(outcome.success, true);
    assert.equal(outcome.live, false);
    assert.equal(outcome.provider, "mpesa");
    assert.match(outcome.message, /simulated/i);
  });

  it("refuses a phone number in the wrong format", async () => {
    const provider = new MpesaProvider(MPESA_ENV);
    const outcome = await provider.initiate({
      booking_id: "BK1",
      amount: 45000,
      payment_details: { phone: "12345" },
    });
    assert.equal(outcome.success, false);
    assert.match(outcome.error, /phone number/i);
  });

  it("reads a successful callback", () => {
    const provider = new MpesaProvider(MPESA_ENV);
    const body = {
      ResultCode: 0,
      CheckoutRequestID: "ws_CO_123",
      Amount: 45000,
      ReceiptNumber: "QJG1234",
      BusinessShortCode: "174379",
    };
    assert.equal(provider.verifyWebhook(new Headers(), body), true);
    const event = provider.parseWebhook(body);
    assert.equal(event.status, "completed");
    assert.equal(event.reference, "ws_CO_123");
    assert.equal(event.amount, 45000);
    assert.equal(event.receipt_number, "QJG1234");
  });

  it("reads a failed callback", () => {
    const provider = new MpesaProvider(MPESA_ENV);
    const event = provider.parseWebhook({ ResultCode: 1032, CheckoutRequestID: "ws_CO_1" });
    assert.equal(event.status, "failed");
  });

  it("refuses a callback for another shortcode", () => {
    const provider = new MpesaProvider(MPESA_ENV);
    const body = { ResultCode: 0, CheckoutRequestID: "ws_CO_1", BusinessShortCode: "999999" };
    assert.equal(provider.verifyWebhook(new Headers(), body), false);
  });
});

describe("Stripe provider", () => {
  it("reports whether it is configured", () => {
    assert.equal(new StripeProvider({}).isConfigured(), false);
    assert.equal(new StripeProvider(STRIPE_ENV).isConfigured(), true);
  });

  it("creates a checkout session and returns the hosted url", async () => {
    const calls = stubFetch([
      { body: { id: "cs_test_1", url: "https://checkout.stripe.com/c/pay/cs_test_1" } },
    ]);

    const provider = new StripeProvider(STRIPE_ENV);
    const outcome = await provider.initiate({
      booking_id: "BK1",
      amount: 45000,
      customer_info: { email: "guest@example.com" },
      return_url: "https://hotel.example/success",
      cancel_url: "https://hotel.example/cancel",
    });

    assert.equal(outcome.success, true);
    assert.equal(outcome.live, true);
    assert.equal(outcome.redirect_url, "https://checkout.stripe.com/c/pay/cs_test_1");
    assert.equal(outcome.transaction_updates.provider_reference, "cs_test_1");

    const body = new URLSearchParams(calls[0].options.body);
    assert.equal(body.get("mode"), "payment");
    assert.equal(body.get("client_reference_id"), "BK1");
    assert.equal(body.get("metadata[booking_id]"), "BK1");
    assert.equal(body.get("customer_email"), "guest@example.com");
    assert.equal(body.get("success_url"), "https://hotel.example/success");
    assert.equal(body.get("line_items[0][price_data][currency]"), "usd");
    // 45000 KES at the default rate becomes 346.50 dollars.
    assert.equal(body.get("line_items[0][price_data][unit_amount]"), "34650");
  });

  it("accepts a correctly signed callback", async () => {
    const provider = new StripeProvider(STRIPE_ENV);
    const payload = JSON.stringify({ type: "checkout.session.completed" });
    const timestamp = Math.floor(Date.now() / 1000).toString();
    const signature = await signPayload(STRIPE_ENV.STRIPE_WEBHOOK_SECRET, timestamp, payload);
    const headers = new Headers({ "stripe-signature": `t=${timestamp},v1=${signature}` });

    assert.equal(await provider.verifyWebhook(headers, {}, payload), true);
  });

  it("refuses a tampered callback", async () => {
    const provider = new StripeProvider(STRIPE_ENV);
    const timestamp = Math.floor(Date.now() / 1000).toString();
    const signature = await signPayload(STRIPE_ENV.STRIPE_WEBHOOK_SECRET, timestamp, "original");
    const headers = new Headers({ "stripe-signature": `t=${timestamp},v1=${signature}` });

    assert.equal(await provider.verifyWebhook(headers, {}, "tampered"), false);
  });

  it("refuses a callback signed with the wrong secret", async () => {
    const provider = new StripeProvider(STRIPE_ENV);
    const payload = "payload";
    const timestamp = Math.floor(Date.now() / 1000).toString();
    const signature = await signPayload("whsec_other", timestamp, payload);
    const headers = new Headers({ "stripe-signature": `t=${timestamp},v1=${signature}` });

    assert.equal(await provider.verifyWebhook(headers, {}, payload), false);
  });

  it("refuses a stale callback", async () => {
    const provider = new StripeProvider(STRIPE_ENV);
    const payload = "payload";
    const timestamp = (Math.floor(Date.now() / 1000) - 600).toString();
    const signature = await signPayload(STRIPE_ENV.STRIPE_WEBHOOK_SECRET, timestamp, payload);
    const headers = new Headers({ "stripe-signature": `t=${timestamp},v1=${signature}` });

    assert.equal(await provider.verifyWebhook(headers, {}, payload), false);
  });

  it("reads a completed checkout session", () => {
    const provider = new StripeProvider(STRIPE_ENV);
    const event = provider.parseWebhook({
      type: "checkout.session.completed",
      data: {
        object: {
          id: "cs_test_1",
          client_reference_id: "BK1",
          payment_status: "paid",
          amount_total: 34650,
        },
      },
    });
    assert.equal(event.status, "completed");
    assert.equal(event.reference, "BK1");
    assert.equal(event.amount, 346.5);
  });
});

describe("PayPal provider", () => {
  it("reports whether it is configured", () => {
    assert.equal(new PaypalProvider({}).isConfigured(), false);
    assert.equal(new PaypalProvider(PAYPAL_ENV).isConfigured(), true);
  });

  it("creates an order and returns the approval link", async () => {
    const calls = stubFetch([
      { body: { access_token: "paypal-token" } },
      {
        body: {
          id: "ORDER-1",
          status: "CREATED",
          links: [
            { rel: "approve", href: "https://www.paypal.com/checkoutnow?token=ORDER-1" },
            { rel: "self", href: "https://api-m.sandbox.paypal.com/v2/checkout/orders/ORDER-1" },
          ],
        },
      },
    ]);

    const provider = new PaypalProvider(PAYPAL_ENV);
    const outcome = await provider.initiate({
      booking_id: "BK1",
      amount: 45000,
      customer_info: {},
      return_url: "https://hotel.example/success",
      cancel_url: "https://hotel.example/cancel",
    });

    assert.equal(outcome.success, true);
    assert.equal(outcome.live, true);
    assert.equal(outcome.redirect_url, "https://www.paypal.com/checkoutnow?token=ORDER-1");
    assert.equal(outcome.transaction_updates.provider_reference, "ORDER-1");

    const body = JSON.parse(calls[1].options.body);
    assert.equal(body.intent, "CAPTURE");
    assert.equal(body.purchase_units[0].amount.currency_code, "USD");
    assert.equal(body.purchase_units[0].amount.value, "346.50");
    assert.equal(body.application_context.return_url, "https://hotel.example/success");
  });

  it("confirms the webhook signature with PayPal", async () => {
    stubFetch([
      { body: { access_token: "paypal-token" } },
      { body: { verification_status: "SUCCESS" } },
    ]);
    const provider = new PaypalProvider(PAYPAL_ENV);
    const headers = new Headers({
      "transmission-id": "t1",
      "transmission-time": "2026-01-02T12:00:00Z",
      "transmission-sig": "sig",
      "auth_algo": "SHA256withRSA",
      "cert_url": "https://api.paypal.com/cert",
    });
    assert.equal(await provider.verifyWebhook(headers, { id: "w1" }), true);
  });

  it("reads an approved order callback", () => {
    const provider = new PaypalProvider(PAYPAL_ENV);
    const event = provider.parseWebhook({
      event_type: "CHECKOUT.ORDER.APPROVED",
      resource: { id: "ORDER-1", amount: { value: "346.50" } },
    });
    assert.equal(event.status, "completed");
    assert.equal(event.reference, "ORDER-1");
  });
});

describe("bank transfer provider", () => {
  const BANK_ENV = {
    BANK_NAME: "Equity Bank Kenya",
    BANK_ACCOUNT_NAME: "Sarova Hilltop Hotel Limited",
    BANK_ACCOUNT_NUMBER: "1234567890",
  };

  it("reports whether it is configured", () => {
    assert.equal(new BankTransferProvider({}).isConfigured(), false);
    assert.equal(new BankTransferProvider(BANK_ENV).isConfigured(), true);
  });

  it("returns the bank details and a reference", async () => {
    const provider = new BankTransferProvider(BANK_ENV);
    const outcome = await provider.initiate({ booking_id: "BK1", amount: 45000 });

    assert.equal(outcome.success, true);
    assert.equal(outcome.live, true);
    assert.match(outcome.transaction_updates.provider_reference, /^SAROVA-/);
    assert.equal(outcome.transaction_updates.bank_account_number, "1234567890");
  });

  it("accepts a reconciliation callback with the right secret", () => {
    const provider = new BankTransferProvider({
      ...BANK_ENV,
      BANK_WEBHOOK_SECRET: "right-secret",
    });
    const headers = new Headers({ "x-webhook-secret": "right-secret" });
    assert.equal(provider.verifyWebhook(headers, {}), true);
  });

  it("refuses a reconciliation callback with the wrong secret", () => {
    const provider = new BankTransferProvider({
      ...BANK_ENV,
      BANK_WEBHOOK_SECRET: "right-secret",
    });
    const headers = new Headers({ "x-webhook-secret": "wrong-secret" });
    assert.equal(provider.verifyWebhook(headers, {}), false);
  });
});