"""Stage existing home page from stdin. Optional reviewed press asset only.

Pass --site DIR to use the original local Office capture if it is present.
Absent press folder: use the text layout; an unreviewed replacement is an error.
"""
import argparse
import os
import re
from pathlib import Path
import sys
from validate_site import sha256

ASSET = "press/mac-01-museum.png"
EXPECTED_SHA = "03f71def1cde3ac39c10839b22ca1ce8e267cd58e805bfa97b89df2b82382eda"
FRAME = """<style id="office-frame">
body{overflow-wrap:anywhere}
main{max-width:68rem;padding:clamp(1rem,4vw,3.75rem) clamp(1rem,4vw,2.5rem)}
main>nav{gap:.1rem 1.15rem;align-items:center;margin-bottom:1.5rem;border-bottom:1px solid var(--line);padding-bottom:.6rem}
main>nav a,.apps a{display:flex;align-items:center;min-height:44px;text-underline-offset:.23em}
main>nav a:first-child{color:var(--ink);font-weight:750;margin-right:auto;text-decoration:none}
main :is(a,summary):focus-visible{outline:3px solid currentColor;outline-offset:3px}
main>p,main>ul:not(.apps),main>section>p{max-width:72ch}
.rc-cover{background:#20352d;color:#fdf9ea;padding:clamp(1.2rem,3.8vw,2.8rem);border-radius:1rem}
.rc-cover h1{font:normal clamp(2.35rem,5vw,4.7rem)/1.02 Georgia,serif;letter-spacing:-.045em;text-wrap:balance;margin-bottom:1.1rem}
.rc-cover p.lead{color:inherit;font-size:1.05rem;line-height:1.55;max-width:55ch;margin-bottom:0}
.rc-cover .folio{color:#ffdb80;font:600 .8rem/1.4 ui-monospace,monospace;letter-spacing:.09em;text-transform:uppercase;margin:0 0 1rem}
.rc-cover figure{margin:1.3rem 0 0}
.rc-cover .desk-action{margin:1rem 0 0}
.rc-cover .desk-action a{color:#20352d;background:#ffdb80;padding:.65rem 1.1rem;border-radius:.5rem;font-weight:700;text-decoration:none}
.rc-cover .desk-action a:focus-visible{outline-color:#ffdb80}
.rc-cover img{display:block;width:100%;height:auto}
.rc-cover figcaption{margin-top:.55rem;font-size:.9rem}
.rc-cover a{color:#ffdb80;display:inline-flex;align-items:center;min-height:44px;text-underline-offset:.22em}
main>p>a:is([href$="/id6809175361"],[data-retro-route]){display:inline-flex;align-items:center;min-height:48px;background:var(--accent);color:var(--paper);font-weight:700;padding:.65rem 1.05rem;border-radius:.45rem;text-decoration:none}
main>p>a:is([href$="/id6809175361"],[data-retro-route]):focus-visible{outline-color:var(--ink)}
main h2{font:600 1.6rem/1.25 Georgia,serif;scroll-margin-top:1rem}
main>ul:not(.apps)>li{margin:.7rem 0}
main .apps{grid-template-columns:repeat(auto-fill,minmax(min(100%,14rem),1fr))}
main .apps li{border-radius:.45rem}
@media(min-width:55rem){.rc-cover.has-art{display:grid;grid-template-columns:1fr 1.2fr;gap:1.2rem;align-items:center}.rc-cover figure{margin:0}}
@media(forced-colors:active){.rc-cover,main>p>a{border:1px solid CanvasText}}
</style>"""


def press_ready(site):
    if site is None:
        return False
    file = site / ASSET
    if file.parent.is_symlink() or file.is_symlink():
        raise ValueError("press path must not be a link")
    if not file.exists():
        return False
    if not file.is_file() or file.stat().st_size > 1600000 or sha256(file) != EXPECTED_SHA:
        raise ValueError("review the changed press capture before use")
    return True


def enhance(html, site=None):
    if os.getenv("RETRO_FRAME_OFF") == "1" or '<style id="office-frame">' in html:
        return html
    title = '<h1>Retro Computer</h1>'
    lead = '<p class="lead">'
    if any(html.count(token) != 1 for token in (title, lead, '</head>')):
        raise ValueError("expected a unique product title, lead and head")
    start = html.index(title)
    lead_start = html.index(lead)
    if start > lead_start or html[start+len(title):lead_start].strip():
        raise ValueError("review content between title and lead")
    end = html.index('</p>', lead_start) + 4
    art = press_ready(site)
    image = (f'<figure><img src="./{ASSET}" width="2880" height="1800" decoding="async" '
             'alt="The Office: a computer, telephone and tower in a grey cubicle.">'
             f'<figcaption><a href="./{ASSET}">See the Office at full size (PNG, 1.56 MB)</a>'
             '</figcaption></figure>') if art else ''
    classes = "rc-cover has-art" if art else "rc-cover"
    # The selection is limited to this app. Keep the original anchor intact.
    tail = html[end:]
    links = list(re.finditer(
        r'<p>(<a (?:href="https://apps\.apple\.com/app/id6809175361"|'
        r'href="#support" data-retro-route="availability")>[^<]+</a>)</p>', tail))
    if len(links) > 1:
        raise ValueError("ambiguous primary action")
    action = ""
    if links:
        match = links[0]
        action = f'<p class="desk-action">{match[1]}</p>'
        tail = tail[:match.start()] + tail[match.end():]
    cover = (f'<header class="{classes}"><div><p class="folio">Interface museum · 1964–2024</p>'
             + html[start:end] + action + '</div>' + image + '</header>')
    return (html[:start] + cover + tail).replace('</head>', FRAME + '\n</head>')


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--site", type=Path)
    args = cli.parse_args()
    sys.stdout.buffer.write(enhance(sys.stdin.buffer.read().decode("utf-8"), args.site).encode("utf-8"))
