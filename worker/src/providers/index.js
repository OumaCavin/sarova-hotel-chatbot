/**
 * Payment provider registry for the Cloudflare Worker.
 * Author: Cavin Otieno
 */

import { MpesaProvider } from "./mpesa.js";
import { StripeProvider } from "./stripe.js";
import { PaypalProvider } from "./paypal.js";
import { BankTransferProvider } from "./bank.js";

export const PROVIDER_NAMES = ["mpesa", "credit_card", "paypal", "bank_transfer"];

// The webhook paths are named after the provider rather than the payment
// method, so the two vocabularies are mapped onto each other.
export const PROVIDER_ALIASES = {
  stripe: "credit_card",
  card: "credit_card",
  bank: "bank_transfer",
};

/** Return the provider that handles a payment method or a webhook path. */
export function getProvider(name, env) {
  const key = String(name || "").trim().toLowerCase();
  const resolved = PROVIDER_ALIASES[key] || key;
  switch (resolved) {
    case "mpesa":
      return new MpesaProvider(env);
    case "credit_card":
      return new StripeProvider(env);
    case "paypal":
      return new PaypalProvider(env);
    case "bank_transfer":
      return new BankTransferProvider(env);
    default:
      return null;
  }
}

export { MpesaProvider, StripeProvider, PaypalProvider, BankTransferProvider };