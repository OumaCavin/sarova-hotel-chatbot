#!/usr/bin/env python3
"""
Build the deployable static demo site.

The demo folder holds a self-contained copy of the concierge that runs without
a backend. This script assembles those files into the dist folder that is
published to static hosting, together with the PWA assets and the featured
image, so the published site is always reproducible from the repository.

Usage:
    python scripts/build_demo.py
"""

import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = PROJECT_ROOT / "demo"
STATIC_DIR = PROJECT_ROOT / "static"
IMAGES_DIR = PROJECT_ROOT / "images"
DIST_DIR = PROJECT_ROOT / "dist"

# Files copied verbatim into the published site.
PAGE_FILES = {
    "chat.html": "index.html",
    "analytics.html": "analytics.html",
}


def main():
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True)

    copied = []

    for source_name, target_name in PAGE_FILES.items():
        source = DEMO_DIR / source_name
        if not source.exists():
            raise SystemExit("Missing source file: %s" % source)
        shutil.copy2(source, DIST_DIR / target_name)
        copied.append(target_name)

    if STATIC_DIR.exists():
        shutil.copytree(STATIC_DIR, DIST_DIR / "static")
        copied.append("static/")

    if (IMAGES_DIR / "featured.jpg").exists():
        (DIST_DIR / "images").mkdir(exist_ok=True)
        shutil.copy2(IMAGES_DIR / "featured.jpg", DIST_DIR / "images" / "featured.jpg")
        copied.append("images/featured.jpg")

    print("Built static demo in %s" % DIST_DIR)
    for item in sorted(copied):
        print("  + %s" % item)


if __name__ == "__main__":
    main()
