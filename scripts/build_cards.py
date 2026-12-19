#!/usr/bin/env python3
"""Draw the SVGs used in the profile README, each in a light and a dark version.

    python3 scripts/build_cards.py assets assets     # masthead + project cards (static, committed)
    python3 scripts/build_cards.py stats <out_dir>   # stats card (needs GITHUB_TOKEN; run daily by the Action)
    python3 scripts/build_cards.py snapshot data     # data/snapshot.json, run locally with a token that sees private repos

Standard library only, so the GitHub Action needs no installs.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from html import escape

USER = os.environ.get("GH_USER", "olimjongulomov320-eng")

SERIF = '"Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif'
SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Helvetica, Arial, sans-serif'
MONO = 'ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace'

# Warm monochrome with a few washed-out tag colours
THEMES = {
    "light": {
        "ink": "#2F3437", "muted": "#787774", "faint": "#A5A4A0", "border": "#EAEAEA",
        "surface": "#FBFBFA", "track": "#EFEEEA", "bar": ["#2F3437", "#787774", "#B4B3AF", "#D6D5D1"],
        "tags": {"blue": ("#E1F3FE", "#1F6C9F"), "red": ("#FDEBEC", "#9F2F2D"),
                 "green": ("#EDF3EC", "#346538"), "yellow": ("#FBF3DB", "#956400")},
    },
    "dark": {
        "ink": "#E6E5E1", "muted": "#9B9A97", "faint": "#6F6E6B", "border": "#2C2C2B",
        "surface": "#161616", "track": "#262625", "bar": ["#E6E5E1", "#9B9A97", "#5E5D5A", "#3E3D3B"],
        "tags": {"blue": ("#1A2B38", "#8CC4EA"), "red": ("#3A2222", "#E8A29E"),
                 "green": ("#1F2D21", "#9CCB9F"), "yellow": ("#3A3020", "#E2C072")},
    },
}

# One-time, quiet motion. Everything rests at its final state, so a viewer
# without animation (or with reduced motion) simply sees the finished drawing.
STYLE = """
@media (prefers-reduced-motion: no-preference) {
  .in { animation: up .6s cubic-bezier(.16,1,.3,1) backwards; }
  .draw { animation: draw 1.4s cubic-bezier(.65,0,.35,1) .15s backwards; }
  .grow { transform-box: fill-box; transform-origin: left center; animation: grow .9s cubic-bezier(.16,1,.3,1) backwards; }
  .breathe { animation: breathe 3.2s ease-in-out infinite; }
}
@keyframes up { from { opacity: 0; transform: translateY(12px); } }
@keyframes draw { from { stroke-dashoffset: 840; } }
@keyframes grow { from { transform: scaleX(0); } }
@keyframes breathe { 50% { opacity: .3; } }
"""


def svg(w, h, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(label)}"><style>{STYLE}</style>{body}</svg>\n')


def delay(ms):
    return f' style="animation-delay:{ms}ms"' if ms else ""


def pill(x_right, y, text, colors, ms=0, dot=False):
    """Small uppercase tag, right edge at x_right (or left edge if x_right is negative)."""
    bg, fg = colors
    w = len(text) * 6.9 + 20 + (12 if dot else 0)
    x = x_right - w if x_right >= 0 else -x_right
    d = (f'<circle class="breathe" cx="{x + 13}" cy="{y + 10}" r="3" fill="{fg}"/>') if dot else ""
    tx = x + (22 if dot else 10)
    return (f'<g class="in"{delay(ms)}><rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="20" rx="10" fill="{bg}"/>{d}'
            f'<text x="{tx:.1f}" y="{y + 14}" font-family=\'{MONO}\' font-size="10.5" letter-spacing=".8" '
            f'fill="{fg}">{escape(text)}</text></g>')


# ---------- masthead ----------

def masthead(theme):
    t = THEMES[theme]
    W, H = 840, 196
    b = [
        f'<text class="in" x="0" y="34" font-family=\'{MONO}\' font-size="11" letter-spacing="1.6" fill="{t["muted"]}">'
        f'FREELANCE DEVELOPER / TASHKENT, UZBEKISTAN</text>',
        pill(W, 20, "AVAILABLE FOR WORK", t["tags"]["green"], 80, dot=True),
        f'<text class="in"{delay(120)} x="-2" y="104" font-family=\'{SERIF}\' font-size="54" letter-spacing="-1.2" '
        f'fill="{t["ink"]}">Olimjon Gulomov</text>',
        f'<text class="in"{delay(220)} x="0" y="142" font-family=\'{SERIF}\' font-style="italic" font-size="19" '
        f'fill="{t["muted"]}">Websites and AI tools, lately mostly for law firms.</text>',
        f'<text class="in"{delay(320)} x="{W}" y="142" text-anchor="end" font-family=\'{MONO}\' font-size="11" '
        f'letter-spacing="1.6" fill="{t["faint"]}">UZ / RU / EN</text>',
        f'<line class="draw" x1="0" y1="176" x2="{W}" y2="176" stroke="{t["ink"]}" stroke-width="1" '
        f'stroke-dasharray="840" stroke-dashoffset="0"/>',
        f'<line class="draw" x1="0" y1="180" x2="{W}" y2="180" stroke="{t["border"]}" stroke-width="1" '
        f'stroke-dasharray="840" stroke-dashoffset="0" style="animation-delay:300ms"/>',
    ]
    return svg(W, H, "".join(b), "Olimjon Gulomov. Freelance developer in Tashkent. Available for work.")


# ---------- project cards ----------

PROJECTS = [
    ("cyberqalqon", "Cyber Qalqon", "EDTECH", "blue", "cyber-qalqon.uz",
     "A place to learn cybersecurity and AI, with lessons and practice problems.", "Next.js, Express, Postgres"),
    ("stratega", "Stratega", "B2B", "yellow", "stratega.uz",
     "Catalog and back office for a company that sells warehouse and welding equipment.", "Next.js, Prisma, Postgres"),
    ("gsp", "GSP legal platform", "LEGAL TECH", "red", "live demo",
     "Case tracking, a kanban board and a document generator for a law firm, all in one HTML file.",
     "JavaScript, LLM APIs"),
    ("agent", "Law firm research agent", "AI AGENT", "green", "private",
     "Give it a firm's name: it checks their history against sources and writes a video script.", "Python, Telegram"),
    ("smartlex", "SmartLex", "LEGAL TECH", "red", "smartlexai.uz",
     "The website for an AI contract tool, in Uzbek, Russian and English.", "HTML, CSS"),
    ("sellerhub", "SellerHub", "E-COMMERCE", "yellow", "private",
     "One dashboard for selling on several marketplaces at once. Still early.", "Next.js, Prisma"),
]


def wrap(text, max_chars):
    lines, line = [], ""
    for word in text.split():
        if len(line) + len(word) + 1 > max_chars and line:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    lines.append(line)
    if len(lines) > 2:
        raise SystemExit(f"description too long for a card: {text!r}")
    return lines


def project_card(p, theme, index):
    _, name, tag, color, where, desc, stack = p
    t = THEMES[theme]
    W, H, pad = 416, 176, 24
    ms = index * 80
    meta = where.upper() if where == "private" else f"{where} \u2197"
    lines = wrap(desc, 52)
    body = [
        f'<g class="in"{delay(ms)}>',
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="8" fill="{t["surface"]}" stroke="{t["border"]}"/>',
        pill(-pad, 22, tag, t["tags"][color]),
        f'<text x="{W - pad}" y="36" text-anchor="end" font-family=\'{MONO}\' font-size="11" '
        f'fill="{t["faint"] if where == "private" else t["muted"]}" letter-spacing="{1.2 if where == "private" else 0}">'
        f'{escape(meta)}</text>',
        f'<text x="{pad}" y="84" font-family=\'{SERIF}\' font-size="24" letter-spacing="-.4" fill="{t["ink"]}">'
        f'{escape(name)}</text>',
    ]
    for i, line in enumerate(lines):
        body.append(f'<text x="{pad}" y="{110 + i * 19}" font-family=\'{SANS}\' font-size="13.5" '
                    f'fill="{t["muted"]}">{escape(line)}</text>')
    body.append(f'<text x="{pad}" y="{H - 22}" font-family=\'{MONO}\' font-size="11" fill="{t["faint"]}">'
                f'{escape(stack)}</text></g>')
    return svg(W, H, "".join(body), f"{name}: {desc}")


# ---------- stats card ----------

NOT_CODE = {"HTML", "CSS", "SCSS", "Shell", "Dockerfile", "Makefile", "Procfile", "Batchfile", "PowerShell"}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""

# Languages and repo count include private repos, which the Action's GITHUB_TOKEN cannot see.
# They come from data/snapshot.json, refreshed locally with: GITHUB_TOKEN=$(gh auth token) ... snapshot data
SNAPSHOT_QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100, after: $after) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
    }
  }
}
"""


def gql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json",
                 "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]


def snapshot():
    langs, total, after = {}, 0, None
    while True:
        repos = gql(SNAPSHOT_QUERY, {"login": USER, "after": after})["repositories"]
        total = repos["totalCount"]
        for repo in repos["nodes"]:
            for e in repo["languages"]["edges"]:
                name = e["node"]["name"]
                size, color = langs.get(name, (0, e["node"]["color"]))
                langs[name] = (size + e["size"], color or "#8b949e")
        if not repos["pageInfo"]["hasNextPage"]:
            break
        after = repos["pageInfo"]["endCursor"]
    return {"repos": total, "languages": {n: {"bytes": s, "color": c} for n, (s, c) in langs.items()},
            "taken": dt.date.today().isoformat()}


def summarize(user, snap):
    cal = user["contributionsCollection"]["contributionCalendar"]
    counts = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    langs = {n: v["bytes"] for n, v in snap["languages"].items() if n not in NOT_CODE}
    total = sum(langs.values()) or 1
    top = [(n, s / total * 100) for n, s in sorted(langs.items(), key=lambda kv: -kv[1])]
    return {
        "contributions": cal["totalContributions"],
        "active_days": sum(1 for c in counts if c),
        "longest_streak": longest,
        "repos": snap["repos"],
        "languages": [x for x in top if x[1] >= 1][:4],
    }


def stats_card(s, theme):
    t = THEMES[theme]
    W, H, pad = 840, 196, 28
    stats = [
        (f"{s['contributions']:,}", "contributions"),
        (str(s["active_days"]), "active days"),
        (f'{s["longest_streak"]}<tspan font-size="22"> days</tspan>', "longest streak"),
        (str(s["repos"]), "repositories"),
    ]
    b = [f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="8" fill="{t["surface"]}" stroke="{t["border"]}"/>',
         f'<text class="in" x="{pad}" y="40" font-family=\'{MONO}\' font-size="11" letter-spacing="1.6" '
         f'fill="{t["muted"]}">THE LAST TWELVE MONTHS</text>']
    col = (W - 2 * pad) / len(stats)
    for i, (num, label) in enumerate(stats):
        x = pad + i * col
        b.append(f'<g class="in"{delay(80 + i * 80)}>'
                 f'<text x="{x:.0f}" y="90" font-family=\'{SERIF}\' font-size="36" letter-spacing="-.6" '
                 f'fill="{t["ink"]}">{num}</text>'
                 f'<text x="{x + 1:.0f}" y="112" font-family=\'{SANS}\' font-size="13" fill="{t["muted"]}">'
                 f'{label}</text></g>')
    bar_w, x = W - 2 * pad, float(pad)
    b.append(f'<rect x="{pad}" y="138" width="{bar_w}" height="6" rx="3" fill="{t["track"]}"/>')
    shown = sum(p for _, p in s["languages"]) or 100
    for i, (_, pct) in enumerate(s["languages"]):
        w = bar_w * pct / shown - (2 if i < len(s["languages"]) - 1 else 0)
        b.append(f'<rect class="grow" x="{x:.1f}" y="138" width="{w:.1f}" height="6" rx="1" '
                 f'fill="{t["bar"][i % 4]}"{delay(450 + i * 120)}/>')
        x += bar_w * pct / shown
    lx = pad
    for i, (name, pct) in enumerate(s["languages"]):
        b.append(f'<g class="in"{delay(500 + i * 80)}><rect x="{lx}" y="160" width="8" height="8" rx="1" '
                 f'fill="{t["bar"][i % 4]}"/><text x="{lx + 14}" y="168" font-family=\'{SANS}\' font-size="12.5" '
                 f'fill="{t["ink"]}">{escape(name)}<tspan fill="{t["muted"]}"> {pct:.0f}%</tspan></text></g>')
        lx += 14 + len(name) * 7.2 + 48
    return svg(W, H, "".join(b), f"{s['contributions']} contributions in the last twelve months")


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    mode, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)

    def write(name, text):
        with open(os.path.join(out, name), "w") as f:
            f.write(text)

    if mode == "snapshot":
        write("snapshot.json", json.dumps(snapshot(), indent=2))
    elif mode == "assets":
        for theme in THEMES:
            write(f"masthead-{theme}.svg", masthead(theme))
            for i, p in enumerate(PROJECTS):
                write(f"card-{p[0]}-{theme}.svg", project_card(p, theme, i % 2))
    elif mode == "stats":
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "..", "data", "snapshot.json")) as f:
            snap = json.load(f)
        s = summarize(gql(QUERY, {"login": USER}), snap)
        for theme in THEMES:
            write(f"stats-{theme}.svg", stats_card(s, theme))
        print(json.dumps(s))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
