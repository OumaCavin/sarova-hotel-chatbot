#!/usr/bin/env bash
# Deploy the Sarova concierge to Cloudflare Workers from a workstation.
# Author: Cavin Otieno
#
# The GitHub Actions workflow uses cloudflare/wrangler-action instead. This
# script is the local equivalent for manual deployments.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

bash worker/prepare-config.sh
npx wrangler deploy --config wrangler.deploy.toml
rm -f wrangler.deploy.toml
