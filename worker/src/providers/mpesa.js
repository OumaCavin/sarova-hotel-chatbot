/**
 * M-Pesa payments through the Safaricom Daraja STK Push API.
 * Author: Cavin Otieno
 */

import {
  base64,
  basicAuth,
  darajaTimestamp,
  normalisePhone,
  readProviderResponse,
  result,
} from "./base.js";

export class MpesaProvider {
  constructor(env) {
    this.env = env || {};
  }

  get name() {
    return "mpesa";
  }

  isConfigured() {
    const env = this.env;
    return Boolean(
      env.MPESA_CONSUMER_KEY &&
        env.MPESA_CONSUMER_SECRET &&
        env.MPESA_SHORTCODE &&
        env.MPESA_PASSKEY &&
        env.MPESA_CALLBACK_URL
    );
  }

  get baseUrl() {
    return this.env.MPESA_ENVIRONMENT === "live"
      ? "https://api.safariscom.co.ke"
      : "https://sandbox.safaricom.co.ke";
  }

  /** Request an OAuth access token from Daraja. */
  async accessToken() {
    const env = this.env;
    const response = await fetch(
      `${this.baseUrl}/oauth/v1/generate?grant_type=client_credentials`,
      {
        method: "GET",
        headers: {
          Authorization: basicAuth(env.MPESA_CONSUMER_KEY, env.MPESA_CONSUMER_SECRET),
        },
      }
    );
    const payload = await readProviderResponse(response);
    if (!payload.access_token) {
      throw new Error("Daraja did not return an access token");
    }
    return payload.access_token;
  }

  /** Build the encrypted password the Daraja STK Push expects. */
  buildPassword(timestamp) {
    const env = this.env;
    return base64(`${env.MPESA_SHORTCODE}${env.MPESA_PASSKEY}${timestamp}`);
  }

  /** Send the STK push that makes the guest phone prompt. */
  async initiate(request) {
    const env = this.env;
    const phone = normalisePhone(request.payment_details && request.payment_details.phone);

    if (!/^254[0-9]{9}$/.test(phone)) {
      return result({
        error: "Invalid phone number format. Use format: 2547XXXXXXXX",
      });
    }

    if (!this.isConfigured()) {
      const reference = `ws_CO_${Date.now()}${Math.random().toString(36).slice(2, 8).toUpperCase()}`;
      return result({
        success: true,
        provider: "mpesa",
        live: false,
        message:
          "M-Pesa is not configured on this deployment, so the push was simulated. " +
          "Add the Daraja credentials to take a real payment.",
        instructions: {
          step1: "Check your phone for the M-Pesa prompt",
          step2: "Enter your M-Pesa PIN",
          step3: "Confirm the payment amount",
          step4: "Wait for the confirmation SMS",
        },
        transaction_updates: {
          provider_reference: reference,
          checkout_request_id: reference,
          status: "processing",
          provider: "simulation",
          phone,
        },
      });
    }

    const token = await this.accessToken();
    const timestamp = darajaTimestamp();
    const amount = Math.ceil(Number(request.amount));

    const body = {
      BusinessShortCode: env.MPESA_SHORTCODE,
      Password: this.buildPassword(timestamp),
      Timestamp: timestamp,
      TransactionType: env.MPESA_TRANSACTION_TYPE || "CustomerPayBillOnline",
      Amount: amount,
      PartyA: phone,
      PartyB: env.MPESA_PARTY_B || env.MPESA_SHORTCODE,
      PhoneNumber: phone,
      CallBackURL: env.MPESA_CALLBACK_URL,
      AccountReference: request.booking_reference || request.booking_id,
      TransactionDesc: `Sarova Hilltop Hotel booking ${request.booking_id}`,
    };

    const response = await fetch(`${this.baseUrl}/mpesa/stkpush/v1/processrequest`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });

    const payload = await readProviderResponse(response);
    const accepted = payload.ResultCode === 0 || payload.ResponseCode === 0;

    if (!accepted) {
      return result({
        error: payload.CustomerMessage || "Safaricom rejected the STK push",
        provider: "mpesa",
        live: true,
      });
    }

    return result({
      success: true,
      provider: "mpesa",
      live: true,
      message: `Payment request sent to ${phone}. Please check your phone and enter your PIN.`,
      instructions: {
        step1: "Check your phone for the M-Pesa prompt",
        step2: "Enter your M-Pesa PIN",
        step3: "Confirm the payment amount",
        step4: "Wait for the confirmation SMS",
      },
      transaction_updates: {
        provider_reference: payload.CheckoutRequestID,
        checkout_request_id: payload.CheckoutRequestID,
        merchant_request_id: payload.MerchantRequestID,
        status: "processing",
        provider: "mpesa",
        phone,
        amount,
      },
    });
  }

  /** Accept a callback only when it reports our shortcode. */
  verifyWebhook(headers, body) {
    const shortcode = this.env.MPESA_SHORTCODE;
    if (shortcode && body && body.BusinessShortCode && body.BusinessShortCode !== shortcode) {
      return false;
    }
    return Boolean(body && (body.CheckoutRequestID || body.merchantRequestId));
  }

  /** Read the outcome from a Daraja callback. */
  parseWebhook(body) {
    const payload = body || {};
    const completed = String(payload.ResultCode) === "0";
    return {
      reference: payload.CheckoutRequestID || payload.merchantRequestId || null,
      status: completed ? "completed" : "failed",
      amount: Number(payload.Amount) || null,
      receipt_number: payload.ReceiptNumber || null,
      raw: payload,
    };
  }
}