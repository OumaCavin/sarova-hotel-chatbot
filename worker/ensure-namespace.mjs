/**
 * Provision the Workers KV namespace used by the concierge.
 * Author: Cavin Otieno
 *
 * Finds the namespace by title and creates it when it does not exist yet, then
 * prints the namespace id so the deployment can bind it.
 */

import { execSync } from "node:child_process";

const title = process.argv[2] || "sarova-concierge";

function listNamespaces() {
  const raw = execSync("npx wrangler kv namespace list --json", {
    encoding: "utf8",
    stdio: ["ignore", "pipe", "ignore"],
  });
  const parsed = JSON.parse(raw);
  if (Array.isArray(parsed)) {
    return parsed;
  }
  return parsed.result || parsed.namespaces || [];
}

let namespaces = listNamespaces();
let match = namespaces.find((entry) => entry.title === title);

if (!match) {
  console.log(`Creating the "${title}" KV namespace`);
  execSync(`npx wrangler kv namespace create ${title}`, { stdio: "inherit" });
  namespaces = listNamespaces();
  match = namespaces.find((entry) => entry.title === title);
}

if (!match) {
  console.error(`Could not provision the "${title}" KV namespace`);
  process.exit(1);
}

console.log(match.id);
