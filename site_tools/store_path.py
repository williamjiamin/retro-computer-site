"""Stage the correct home-page destination without contacting a store.

Do not infer store availability from entitlement code. Unconfirmed builds
route to existing support. Set RETRO_STORE_CONFIRMED=1 only after manually
confirming the exact listing, developer and region in the release window.
Run on the original input on every build. No checkout or account access.
"""
import os
import sys
from validate_site import Page

TARGET = "https://apps.apple.com/app/id6809175361"
ORIGINAL = f'<a href="{TARGET}">Retro Computer on the App Store</a>'
FALLBACK = '<a href="#support" data-retro-route="availability">Ask about app availability</a>'


def enhance(html):
    if os.getenv("RETRO_ROUTE_OFF") == "1":
        return html
    page = Page()
    page.feed(html)
    page.close()
    if page.duplicates or "support" not in page.ids or html.count(ORIGINAL) + html.count(FALLBACK) != 1:
        raise ValueError("expected one known product link and a unique support section")
    if html.count(TARGET) != html.count(ORIGINAL):
        raise ValueError("unexpected extra listing reference; inspect the changed source")
    if os.getenv("RETRO_STORE_CONFIRMED") == "1":
        return html.replace(FALLBACK, ORIGINAL)
    return html.replace(ORIGINAL, FALLBACK)


if __name__ == "__main__":
    sys.stdout.buffer.write(enhance(sys.stdin.buffer.read().decode("utf-8")).encode("utf-8"))
