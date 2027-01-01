/**
 * Provision the Workers KV namespace used by the concierge.
 * Author: Cavin Otieno
 *
 * Finds the namespace by title and creates it when it does not exist yet, then
 * prints the namespace id so the deployment can bind it. The wrangler CLI does
 * not offer a machine readable listing, so the identifier is read from the
 * command output.
 */

import { execSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const title = process.argv[2] || "sarova-concierge";
const here = dirname(fileURLToPath(import.meta.url));
const local = join(here, "node_modules", ".bin", "wrangler");
const wrangler = existsSync(local) ? local : "npx wrangler";

const NAMESPACE_ID = /([0-9a-f]{32})/i;

function run(args) {
  return execSync(`"${wrangler}" ${args}`, {
    encoding: "utf8",
    stdio: ["ignore", "pipe", "inherit"],
  });
}

/** Look for the namespace id in the listing table. */
function findExisting() {
  let output;
  try {
    output = run("kv namespace list");
  } catch (err) {
    return null;
  }
  for (const line of output.split("\n")) {
    if (!line.includes(title)) {
      continue;
    }
    const match = NAMESPACE_ID.exec(line);
    if (match) {
      return match[1];
    }
  }
  return null;
}

let id = findExisting();

if (!id) {
  console.log(`Creating the "${title}" KV namespace`);
  const output = run(`kv namespace create ${title}`);
  const match = NAMESPACE_ID.exec(output);
  if (!match) {
    console.error(`Could not determine the id of the "${title}" KV namespace`);
    process.exit(1);
  }
  id = match[1];
}

console.log(id);
