#!/usr/bin/env python3
"""Build link-preview images and tags for 6:05 Markets at Cornell.

For every page, writes the Open Graph / Twitter tags that LinkedIn, iMessage,
Slack and X read when someone shares a link. Reports get their own 1200x630
card (desk, headline, byline, cover chart); every other page uses the site card.
Cards are rendered with headless Google Chrome into site/share/.

Usage: python3 scripts/make_share_images.py
Set SITE_URL once the domain is live, then run it again: most scrapers
need an absolute image URL.
"""
import html, re, subprocess, tempfile
from pathlib import Path

SITE_URL = ""  # e.g. "https://cornell.605-markets.com" at launch
ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = SITE / "share"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
W, H = 1200, 630


def grab(pattern, text, default=""):
    m = re.search(pattern, text, re.S)
    return m.group(1).strip() if m else default


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s).strip()


def logo_svg(page):
    return grab(r'(<svg class="logo".*?</svg>)', page)


def covers():
    """Map report file -> cover SVG, taken from the Research grid."""
    research = (SITE / "research.html").read_text()
    return dict(re.findall(r'<a class="rcard" href="([^"]+)".*?(<svg class="cover".*?</svg>)', research, re.S))


def card_html(body):
    fonts = grab(r'(<link rel="preconnect".*?display=swap">)', (SITE / "index.html").read_text())
    return f"""<!doctype html><html><head><meta charset="utf-8">{fonts}
<link rel="stylesheet" href="{(SITE / 'styles.css').as_uri()}">
<style>
  html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:var(--ground)}}
  .card{{box-sizing:border-box;width:{W}px;height:{H}px;padding:56px 64px;display:flex;flex-direction:column;border-top:10px solid var(--accent)}}
  .card .logo{{width:330px;height:auto}}
  .row{{flex:1;display:flex;gap:48px;align-items:center;margin-top:24px}}
  .text{{flex:1;display:flex;flex-direction:column;gap:18px}}
  .k{{font-family:var(--mono);font-size:20px;letter-spacing:.16em;text-transform:uppercase}}
  .t{{font-family:var(--serif);font-size:58px;line-height:1.08;color:var(--headline);text-wrap:balance}}
  .site .t{{font-size:64px}}
  .b{{font-family:var(--mono);font-size:18px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted-2)}}
  .cover-wrap{{width:440px;flex:none;border:1px solid var(--hairline-2)}}
  .cover-wrap svg{{display:block;width:100%;height:auto}}
</style></head><body>{body}</body></html>"""


def render(html_doc, out):
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(html_doc)
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--disable-gpu",
                    f"--window-size={W},{H}", "--virtual-time-budget=4000",
                    f"--screenshot={out}", Path(f.name).as_uri()],
                   check=True, capture_output=True)
    Path(f.name).unlink()


def tags(title, desc, image, page_name, kind):
    url = f"{SITE_URL}/{page_name}" if SITE_URL else page_name or "index.html"
    img = f"{SITE_URL}/{image}" if SITE_URL else image
    e = lambda s: html.escape(s, quote=True)
    return ("\n"
            f'<meta property="og:site_name" content="6:05 Markets at Cornell">\n'
            f'<meta property="og:type" content="{kind}">\n'
            f'<meta property="og:title" content="{e(title)}">\n'
            f'<meta property="og:description" content="{e(desc)}">\n'
            f'<meta property="og:url" content="{e(url)}">\n'
            f'<meta property="og:image" content="{e(img)}">\n'
            f'<meta property="og:image:width" content="{W}">\n'
            f'<meta property="og:image:height" content="{H}">\n'
            f'<meta name="twitter:card" content="summary_large_image">\n')


def set_tags(path, block):
    page = path.read_text()
    if "<!--share-->" in page:
        page = re.sub(r"<!--share-->.*?<!--/share-->", lambda _: f"<!--share-->{block}<!--/share-->", page, flags=re.S)
    else:
        page = page.replace("</head>", f"<!--share-->{block}<!--/share-->\n</head>", 1)
    path.write_text(page)


def main():
    OUT.mkdir(exist_ok=True)
    index = (SITE / "index.html").read_text()
    logo = logo_svg(index)
    tagline = strip_tags(grab(r'<p class="tagline">(.*?)</p>', index))

    site_card = card_html(f'<div class="card site">{logo}<div class="row"><div class="text">'
                          f'<span class="k" style="color:var(--accent)">Cornell University · Student-led research</span>'
                          f'<span class="t">{tagline}</span></div></div></div>')
    render(site_card, OUT / "site.png")
    print("share/site.png")

    cover_for = covers()
    for path in sorted(SITE.glob("*.html")):
        page = path.read_text()
        title = grab(r"<title>(.*?)</title>", page).replace(" · 6:05 Markets at Cornell", "")
        desc = html.unescape(grab(r'<meta name="description" content="([^"]*)"', page))
        if path.name.startswith("report-"):
            kicker = grab(r'(<span class="kicker"[^>]*>.*?</span>)\s*<h1', page)
            kicker = re.sub(r'<span class="draft-pill">.*?</span>', "", kicker).replace('class="kicker"', 'class="k"')
            headline = grab(r"<h1>(.*?)</h1>", page)
            byline = " · ".join(strip_tags(s) for s in re.findall(r"<span>(.*?)</span>", grab(r'<div class="byline">(.*?)</div>', page))[:2])
            cover = cover_for.get(path.name, "")
            body = (f'<div class="card">{logo}<div class="row"><div class="text">'
                    f'{kicker}<span class="t">{headline}</span>'
                    f'<span class="b">{byline}</span></div>'
                    + (f'<div class="cover-wrap">{cover}</div>' if cover else "") + "</div></div>")
            image = f"share/{path.stem}.png"
            render(card_html(body), SITE / image)
            print(image)
            set_tags(path, tags(strip_tags(headline), desc, image, path.name, "article"))
        else:
            set_tags(path, tags("6:05 Markets at Cornell" if path.name == "index.html" else f"{title} · 6:05 Markets at Cornell",
                                desc, "share/site.png", "" if path.name == "index.html" else path.name, "website"))


if __name__ == "__main__":
    main()
