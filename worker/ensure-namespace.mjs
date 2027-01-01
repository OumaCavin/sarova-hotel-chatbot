/**
 * Provision the Workers KV namespace used by the concierge.
 * Author: Cavin Otieno
 *
 * The namespace is looked up and created through the Cloudflare REST API,
 * which returns the identifier as plain JSON. The wrangler command line is
 * only used as a fallback, because its listing output is a formatted table
 * that cannot be read reliably.
 */

import { execSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const title = process.argv[2] || "sarova-concierge";
const accountId = process.env.CLOUDFLARE_ACCOUNT_ID;
const token = process.env.CLOUDFLARE_API_TOKEN;

const here = dirname(fileURLToPath(import.meta.url));
const local = join(here, "node_modules", ".bin", "wrangler");
const wrangler = existsSync(local) ? local : "npx wrangler";

const API_ROOT = "https://api.cloudflare.com/client/v4/accounts";

async function apiCall(method, path, body) {
  if (!accountId || !token) {
    throw new Error("CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN must be set");
  }
  const response = await fetch(`${API_ROOT}${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: body ? JSON.stringify(body) : undefined,
  });

  const payload = await response.json().catch(() => ({}));
  if (!response.ok || payload.success === false) {
    const errors = (payload.errors || [])
      .map((entry) => entry.message)
      .join(", ");
    throw new Error(`${method} ${path} failed (${response.status}): ${errors}`);
  }
  return payload.result;
}

/** Find the namespace id by title. */
async function findNamespace() {
  const namespaces = await apiCall("GET", `/${accountId}/storage/kv/namespaces`);
  const match = (namespaces || []).find((entry) => entry.title === title);
  return match ? match.id : null;
}

/** Create the namespace and return its id. */
async function createNamespace() {
  const created = await apiCall("POST", `/${accountId}/storage/kv/namespaces`, {
    title,
  });
  if (!created || !created.id) {
    throw new Error(`The "${title}" namespace was created without an id`);
  }
  return created.id;
}

/** Fall back to the command line when the API is not available. */
function createWithCli() {
  const output = execSync(`"${wrangler}" kv namespace create ${title}`, {
    encoding: "utf8",
    stdio: ["ignore", "pipe", "inherit"],
  });
  const match = /([0-9a-f]{32})/i.exec(output);
  if (!match) {
    throw new Error(`Could not determine the id of the "${title}" namespace`);
  }
  return match[1];
}

let id = null;

try {
  id = await findNamespace();
  if (id) {
    console.log(`Using the existing "${title}" namespace`);
  } else {
    id = await createNamespace();
    console.log(`Created the "${title}" namespace`);
  }
} catch (err) {
  console.error(`Cloudflare API unavailable: ${err.message}`);
  console.error("Falling back to the wrangler command line");
  id = createWithCli();
}

console.log(id);
