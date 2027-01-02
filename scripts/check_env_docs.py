#!/usr/bin/env python3
"""
Check that every environment variable the application reads is documented.

A credential that the code reads but the documentation forgets is the kind of
gap that only shows up at the moment somebody tries to take a real payment.
This script reads the variable names out of the source and out of the
documentation and reports any mismatch.

Usage:
    python scripts/check_env_docs.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Patterns that read an environment variable in the Python code.
PYTHON_PATTERNS = (
    re.compile(r"os\.environ\.get\(\s*[\"']([A-Z0-9_]+)[\"']"),
    re.compile(r"os\.environ\[\s*[\"']([A-Z0-9_]+)[\"']"),
    re.compile(r"os\.getenv\(\s*[\"']([A-Z0-9_]+)[\"']"),
)

# Patterns that read an environment variable in the Worker code.
WORKER_PATTERN = re.compile(r"\benv\.([A-Z][A-Z0-9_]{2,})\b")

# Files that together document the configuration.
DOC_FILES = (
    "docs/SECRETS.md",
    "docs/SETUP.md",
    "docs/PAYMENTS.md",
    ".env.example",
    ".github/workflows/ci.yml",
    ".github/workflows/deploy-cloudflare.yml",
    ".github/workflows/deploy-render.yml",
    ".github/workflows/deploy-railway.yml",
    ".github/workflows/deploy-fly.yml",
)

# Variables that are read but are not configuration the operator supplies.
IGNORED = {
    # The Workers static assets binding, not an environment variable.
    "ASSETS",
    "PATH",
    "HOME",
    "GITHUB_PATH",
    "GITHUB_ENV",
    "GITHUB_OUTPUT",
    "GITHUB_WORKSPACE",
    "GITHUB_SHA",
    "GITHUB_REF",
    "GITHUB_REPOSITORY",
    "GITHUB_TOKEN",
    "GITHUB_ACTIONS",
    "GITHUB_RUN_ID",
    "RUNNER_OS",
    "RUNNER_ARCH",
    "RUNNER_TEMP",
    "CI",
    "PWD",
    "OLDPWD",
    "SHELL",
    "LANG",
    "LC_ALL",
    "TERM",
    "USER",
    "SHLVL",
    "NPM_CONFIG_PREFIX",
    "NODE_VERSION",
    "PYTHON_VERSION",
    "TEMP",
    "TMPDIR",
    "TZ",
    "FORCE_COLOR",
    "NO_COLOR",
    "PYTHONIOENCODING",
    "PIP_DISABLE_PIP_VERSION_CHECK",
    "PIP_NO_INPUT",
    "DEBIAN_FRONTEND",
    "GIT_AUTHOR_NAME",
    "GIT_AUTHOR_EMAIL",
    "GIT_COMMITTER_NAME",
    "GIT_COMMITTER_EMAIL",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_KEY_0",
    "GIT_CONFIG_VALUE_0",
    "NODE_OPTIONS",
    "NVM_BIN",
    "NVM_DIR",
    "NVM_VERSION",
    "ACTIONS_CACHE_URL",
    "ACTIONS_RESULTS_URL",
    "ACTIONS_ID_TOKEN_REQUEST_URL",
    "ACTIONS_ID_TOKEN_REQUEST_TOKEN",
    "ACTIONS_CACHE_SERVICE_V2",
    "IMAGE_NAME",
    "IMAGE_DIGEST",
}


def python_variables():
    names = set()
    for path in sorted((ROOT / "scripts").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for pattern in PYTHON_PATTERNS:
            names.update(pattern.findall(text))
    return names


def worker_variables():
    names = set()
    for path in sorted((ROOT / "worker" / "src").rglob("*.js")):
        text = path.read_text(encoding="utf-8")
        names.update(WORKER_PATTERN.findall(text))
    return names


def documented_variables():
    names = set()
    for relative in DOC_FILES:
        path = ROOT / relative
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        names.update(re.findall(r"\b([A-Z][A-Z0-9_]{2,})\b", text))
    return names


def main():
    used = (python_variables() | worker_variables()) - IGNORED
    documented = documented_variables()

    missing = sorted(name for name in used if name not in documented)
    stale = sorted(
        name
        for name in documented - used
        if name.startswith(
            (
                "MPESA_",
                "STRIPE_",
                "PAYPAL_",
                "BANK_",
                "PAYMENT_",
                "RATE_",
                "DATABASE_",
                "OPENAI_",
                "HOTEL_",
                "TWILIO_",
            )
        )
    )

    print("Environment variables read by the code: %d" % len(used))
    print("Documented across the guides: %d" % len(documented))

    if missing:
        print("\nRead by the code but missing from the documentation:")
        for name in missing:
            print("  %s" % name)

    if stale:
        print("\nDocumented but never read by the code:")
        for name in stale:
            print("  %s" % name)

    if missing:
        print("\n%d variable(s) are not documented" % len(missing))
        return 1

    print("\nEvery variable the code reads is documented.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
