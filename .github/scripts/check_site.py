"""Static checks for tulpara.com.

1. apps_config.json (and the legacy icons/ copy) feed the "Our other apps"
   screens inside the live apps (After Text, TrivAir). Those apps parse a JSON
   array; a malformed file silently empties the screen, so validate it here.
2. Every local file referenced from index.html must exist.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REQUIRED = ("app_id", "name", "icon_url", "ios_store_link", "android_store_link", "active", "description")
CLOSED = {"sonus_notes", "roam"}  # discontinued products must not be promoted
errors = []


def check_config(rel):
    path = os.path.join(ROOT, rel)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:  # noqa: BLE001
        errors.append(f"{rel}: invalid JSON ({e})")
        return
    if not isinstance(data, list):
        errors.append(f"{rel}: top level must be an array (TrivAir parses a list)")
        return
    seen = set()
    for i, app in enumerate(data):
        where = f"{rel}[{i}]"
        if not isinstance(app, dict):
            errors.append(f"{where}: entry must be an object")
            continue
        for key in REQUIRED:
            if key not in app:
                errors.append(f"{where}: missing '{key}'")
        app_id = app.get("app_id")
        if app_id in seen:
            errors.append(f"{where}: duplicate app_id '{app_id}'")
        seen.add(app_id)
        if app_id in CLOSED:
            errors.append(f"{where}: '{app_id}' is discontinued and must not be listed")
        if not isinstance(app.get("active"), bool):
            errors.append(f"{where}: 'active' must be true/false")
        for key in ("icon_url", "ios_store_link", "android_store_link"):
            value = app.get(key)
            # "" = not in that store yet; anything else must be a full https URL.
            if not isinstance(value, str) or (value and not value.startswith("https://")):
                errors.append(f"{where}: '{key}' must be an https URL or empty (apps open it directly)")
        desc = app.get("description")
        if not isinstance(desc, dict) or not all(isinstance(v, str) and v.strip() for v in desc.values()):
            errors.append(f"{where}: 'description' must map language -> non-empty text")
        elif "en" not in desc:
            errors.append(f"{where}: 'description' needs an 'en' fallback")


def check_html(rel):
    path = os.path.join(ROOT, rel)
    with open(path, encoding="utf-8") as f:
        html = f.read()
    for ref in re.findall(r'(?:src|href)="([^"]+)"', html):
        if re.match(r"^(https?:|mailto:|tel:|#|data:|//)", ref):
            continue
        local = ref.split("#")[0].split("?")[0]
        if local and not os.path.exists(os.path.join(ROOT, local)):
            errors.append(f"{rel}: broken local reference '{ref}'")


check_config("apps_config.json")
check_config("icons/apps_config.json")
for page in ("index.html", "privacy.html", "terms.html"):
    check_html(page)

# The site must not load Google Fonts (privacy page promises no third-party font requests).
for page in ("index.html", "privacy.html", "terms.html", "style.css"):
    with open(os.path.join(ROOT, page), encoding="utf-8") as f:
        text = f.read()
        if "fonts.googleapis.com" in text or "fonts.gstatic.com" in text:
            errors.append(f"{page}: loads Google Fonts; fonts are self-hosted in assets/fonts")

# Store buttons on index.html carry a campaign tag so installs from tulpara.com
# are attributed in App Store Connect / Play Console.
with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
    index_html = f.read()
for url in re.findall(r'href="(https://apps\.apple\.com/[^"]+)"', index_html):
    if "ct=tulpara_web" not in url:
        errors.append(f"index.html: App Store link without ct=tulpara_web: {url}")
for url in re.findall(r'href="(https://play\.google\.com/[^"]+)"', index_html):
    if "referrer=utm_source%3Dtulpara_web" not in url:
        errors.append(f"index.html: Google Play link without referrer=utm_source%3Dtulpara_web: {url}")

if errors:
    print("\n".join(errors))
    sys.exit(1)
print("OK: apps_config.json, icons/apps_config.json, index.html, privacy.html, terms.html")
