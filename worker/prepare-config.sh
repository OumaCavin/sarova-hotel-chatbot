#!/usr/bin/env bash
# Prepare the Cloudflare Workers deployment configuration.
# Author: Cavin Otieno
#
# Provisions the Workers KV namespace on demand and writes the final
# configuration with the namespace id, so a fresh account deploys without any
# manual setup.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

NAMESPACE_TITLE="${KV_NAMESPACE_TITLE:-sarova-concierge}"
CONFIG="wrangler.deploy.toml"

echo "Building the static assets"
python3 scripts/build_demo.py

echo "Resolving the ${NAMESPACE_TITLE} KV namespace"
NAMESPACE_ID="${CLOUDFLARE_KV_NAMESPACE_ID:-}"
if [ -z "$NAMESPACE_ID" ]; then
  NAMESPACE_ID="$(node worker/ensure-namespace.mjs "$NAMESPACE_TITLE" | tail -n 1)"
fi
echo "KV namespace: ${NAMESPACE_ID}"

cat > "$CONFIG" <<EOF
name = "sarova-hotel-chatbot"
main = "worker/src/index.js"
compatibility_date = "2026-12-30"
workers_dev = true

[assets]
directory = "./dist"
binding = "ASSETS"

[observability]
enabled = true

[[kv_namespaces]]
binding = "SAROVA_KV"
id = "${NAMESPACE_ID}"
EOF

echo "Wrote $CONFIG"
