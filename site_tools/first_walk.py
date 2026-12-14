"""Enrich an existing home page on stdin; write only to a fresh staged copy.

RUI handoff: render_walk is a data-only, script-free comparison component.
Product facts pinned to Gate.freeEras, MuseumWing.eras and EraTable.
"""
from html import escape
import os
import sys
from validate_site import Page

# Stable anchor, year, era, room, observation. No content from the visitor.
STOPS = (
    ("paper", 1964, "Paper Terminal", "Terminal Room",
     "Read the last line. On paper you keep the mistake and print the correction underneath."),
    ("ink", 1984, "One-Bit Desktop", "Study",
     "Look for a patch of grey. Move closer: the trick is a pattern of black and white dots."),
    ("edge", 1992, "Grey Bevel", "Office",
     "Find the bright edge of a button. Which side should light up when you press it?"),
    ("tab", 1996, "Tabbed Cream", "Office",
     "Compare the yellow tab with the long title bar in Grey Bevel. How much of the window needs colour?"),
)
STYLE = """<style id="walk-style">
#first-walk .walk-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,17rem),1fr));gap:.65rem}
#first-walk details{border:1px solid var(--line);border-radius:.55rem;align-self:start;overflow-wrap:anywhere}
#first-walk summary{cursor:pointer;min-height:44px;padding:.8rem;font-weight:700}
#first-walk summary:focus-visible{outline:3px solid currentColor;outline-offset:2px}
#first-walk summary span{display:block;margin-left:1.07rem;font:normal .86rem/1.6 ui-monospace,monospace}
#first-walk details[open]{border-color:currentColor}
#first-walk details p{padding:0 .9rem .85rem;margin:0}
#first-walk summary::marker{color:var(--accent)}
@media print{#first-walk details::details-content{content-visibility:visible}}
</style>"""


def render_walk(stops):
    cards = []
    for i, (key, year, era, room, prompt) in enumerate(stops):
        opened = " open" if i == 0 else ""
        cards.append(f'<details id="walk-{escape(key)}"{opened}><summary>{escape(era)}'
                     f'<span>{int(year)} · {escape(room)}</span></summary>'
                     f'<p>{escape(prompt)}</p></details>')
    return '<div class="walk-grid">' + ''.join(cards) + '</div>'


def enhance(html):
    if os.getenv("RETRO_WALK_OFF") == "1":
        return html
    page = Page()
    page.feed(html)
    page.close()
    reserved = {"first-walk", "walk-style"} | {"walk-" + s[0] for s in STOPS}
    if reserved <= page.ids and 'href="#first-walk"' in html and not page.duplicates:
        return html
    support = '<h2 id="support">'
    if (reserved & page.ids or page.duplicates or page.heading_one_count != 1
            or html.count(support) != 1 or html.count("</nav>") != 1
            or html.count("</head>") != 1 or "Four are free." not in html):
        raise ValueError("check the home page and free-era claim before inserting the walk")
    body = ('<section id="first-walk" aria-labelledby="walk-question">'
            '<h2 id="walk-question">Which four desktops are free?</h2>'
            '<p>In Retro Computer, open Eras and choose one of these four. '
            'Open two cards here to compare what changed.</p>' + render_walk(STOPS) + '</section>')
    if "walk-question" in page.ids:
        raise ValueError("walk heading ID already in use")
    return (html.replace('</head>', STYLE + '\n</head>')
            .replace('</nav>', '<a href="#first-walk">Free desktops</a></nav>')
            .replace(support, body + '\n' + support))


if __name__ == "__main__":
    sys.stdout.buffer.write(enhance(sys.stdin.buffer.read().decode("utf-8")).encode("utf-8"))
