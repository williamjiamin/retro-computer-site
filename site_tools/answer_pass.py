"""Offline, deterministic home-page answer pass: stdin → stdout.

Leave support, policy and private showcase intact. Do not add prices or
review claims. Stop on unknown markup instead of writing over an editor.
"""
from html import escape
from html.parser import HTMLParser
import json
import os
import sys
from validate_site import Page

BASE = "https://williamjiamin.github.io/retro-computer-site/"
TITLE = "Retro Computer for iPhone, iPad and Mac | Explore 13 desktops"
DESCRIPTION = ("Explore five museum rooms and 13 working desktops in Retro Computer. "
               "Find game controls, learn how local chat works and get support.")
QUESTIONS = {
    "The assistant.": ("offline-chat", "Can I chat offline?",
        "Yes. The built-in model answers on your device. Other local models need a download "
        "in Chooser ▸ Local Model first. On Mac, the Chooser also offers Apple Intelligence, "
        "a local server and optional cloud providers. If you choose a cloud provider with "
        "your own key (Pro), the text you ask it to process goes to that provider."),
    "Games.": ("play-controls", "How do I play on a phone or a Mac?",
        "Open Games on a desktop and choose a cover. On iPhone and iPad use the on-screen pad. "
        "On Mac use the arrow keys, X and Z. Choose All eras to browse all 40 games."),
}
OLD_TITLE = "<title>Retro Computer</title>"
OLD_DESCRIPTION = ('<meta name="description" content="Retro Computer for iPhone, iPad and Mac '
                   '— a museum of five period rooms and thirteen working retro desktops.">')


class Head(HTMLParser):
    def __init__(self):
        super().__init__()
        self.conflict = False

    def handle_starttag(self, tag, attrs):
        fields = {k: (v or "").lower() for k, v in attrs}
        if ((tag == "link" and "canonical" in fields.get("rel", "").split())
                or (tag == "script" and fields.get("type") == "application/ld+json")
                or (tag == "meta" and "noindex" in fields.get("content", ""))):
            self.conflict = True


def head_fragment():
    # Deliberately a page entity, not an incomplete software rich-result offer.
    graph = {"@context": "https://schema.org", "@type": "WebPage", "url": BASE,
             "name": TITLE, "description": DESCRIPTION, "inLanguage": "en",
             "about": {"@type": "SoftwareApplication", "name": "Retro Computer",
                       "operatingSystem": ["iOS", "iPadOS", "macOS"]}}
    safe = json.dumps(graph, ensure_ascii=False, sort_keys=True).replace("<", "\\u003c")
    return (f'<title>{escape(TITLE)}</title><meta name="description" content="{escape(DESCRIPTION)}">'
            f'<link rel="canonical" href="{BASE}">'
            f'<script type="application/ld+json" id="answer-page">{safe}</script>')


def enhance(html):
    if os.getenv("RETRO_ANSWERS_OFF") == "1":
        return html
    if head_fragment() in html and all(f'id="{v[0]}"' in html for v in QUESTIONS.values()):
        return html
    head = Head()
    head.feed(html)
    page = Page()
    page.feed(html)
    if (head.conflict or page.duplicates or page.heading_one_count != 1
            or html.count(OLD_TITLE) != 1 or html.count(OLD_DESCRIPTION) != 1
            or html.count('<h2>Common questions</h2>') != 1
            or {"answer-page", "offline-chat", "play-controls"} & page.ids):
        raise ValueError("review document identity and current search metadata")
    html = html.replace(OLD_TITLE, head_fragment()).replace(OLD_DESCRIPTION, "")
    for old, (key, title, answer) in QUESTIONS.items():
        begin = f'<li><strong>{old}</strong>'
        if html.count(begin) != 1:
            raise ValueError("review revised FAQ structure")
        start = html.index(begin)
        end = html.index("</li>", start + len(begin))
        original = html[start + len(begin):end]
        known = ("a cloud provider with your own API key (Pro)." if old == "The assistant."
                 else "the arrow keys with X and Z.")
        if '<' in original or not original.rstrip().endswith(known):
            raise ValueError("review revised FAQ answer")
        html = (html[:start] + f'<li id="{key}"><strong>{escape(title)}</strong> '
                + escape(answer) + html[end:])
    return html


if __name__ == "__main__":
    sys.stdout.buffer.write(enhance(sys.stdin.buffer.read().decode("utf-8")).encode("utf-8"))
