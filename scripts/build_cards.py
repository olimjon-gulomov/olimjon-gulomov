#!/usr/bin/env python3
"""Build the animated SVG cards for the profile README.

    python3 scripts/build_cards.py stats <out_dir>   # stats.svg + languages.svg (needs GITHUB_TOKEN)
    python3 scripts/build_cards.py snapshot data     # data/snapshot.json, run locally with a token that sees private repos
    python3 scripts/build_cards.py typing <out_dir>  # typing.svg (no network)

Standard library only, so the GitHub Action needs no installs.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from html import escape

USER = os.environ.get("GH_USER", "olimjongulomov320-eng")

# Palette shared with assets/banner.svg
BG0, BG1 = "#0A0F1C", "#111A2E"
GOLD, GOLD2 = "#E9C77B", "#B8893B"
BLUE = "#7B93F0"
TEXT, MUTED, DIM = "#F5F3EE", "#AAB4C8", "#7E8AA3"
SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif'
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# Markup/config languages hidden from the "code" breakdown
NOT_CODE = {"HTML", "CSS", "SCSS", "Shell", "Dockerfile", "Makefile", "Procfile", "Batchfile", "PowerShell"}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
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
    token = os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]


def fetch():
    return gql(QUERY, {"login": USER})


def snapshot():
    langs, total, after = {}, 0, None
    while True:
        repos = gql(SNAPSHOT_QUERY, {"login": USER, "after": after})["repositories"]
        total = repos["totalCount"]
        for repo in repos["nodes"]:
            for e in repo["languages"]["edges"]:
                name = e["node"]["name"]
                size, color = langs.get(name, (0, e["node"]["color"]))
                langs[name] = (size + e["size"], color or BLUE)
        if not repos["pageInfo"]["hasNextPage"]:
            break
        after = repos["pageInfo"]["endCursor"]
    return {"repos": total, "languages": {n: {"bytes": s, "color": c} for n, (s, c) in langs.items()},
            "taken": dt.date.today().isoformat()}


def summarize(user, snap):
    cc = user["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    counts = [d["contributionCount"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    # current streak: today may still be empty, so start from yesterday in that case
    tail = counts[:-1] if counts and counts[-1] == 0 else counts
    current = 0
    for c in reversed(tail):
        if not c:
            break
        current += 1
    langs = {n: (v["bytes"], v["color"]) for n, v in snap["languages"].items() if n not in NOT_CODE}
    total = sum(s for s, _ in langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1][0])[:5]
    return {
        "contributions": cc["contributionCalendar"]["totalContributions"],
        "best_day": max(counts, default=0),
        "active_days": sum(1 for c in counts if c),
        "current_streak": current,
        "longest_streak": longest,
        "repos": snap["repos"],
        "languages": [(n, s / total * 100, col) for n, (s, col) in top if s / total >= 0.01],
    }


def frame(w, h, body, style=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>
    <linearGradient id="gold" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{GOLD}"/><stop offset="1" stop-color="{GOLD2}"/></linearGradient>
    <radialGradient id="glow" cx="0.9" cy="0" r="0.7"><stop offset="0" stop-color="#3B5BDB" stop-opacity="0.28"/><stop offset="1" stop-color="#3B5BDB" stop-opacity="0"/></radialGradient>
    <pattern id="grid" width="26" height="26" patternUnits="userSpaceOnUse"><path d="M26 0H0V26" fill="none" stroke="#FFFFFF" stroke-opacity="0.04"/></pattern>
    <style>
      .s {{ font-family: {SANS}; }} .m {{ font-family: {MONO}; }}
      .live {{ animation: pulse 2s ease-in-out infinite; }}
      @keyframes pulse {{ 0%,100% {{ opacity: .3 }} 50% {{ opacity: 1 }} }}
      @keyframes rise {{ from {{ opacity: 0; transform: translateY(8px) }} to {{ opacity: 1; transform: none }} }}
      @keyframes flash {{ from, to {{ opacity: 1 }} }}
      @keyframes hide {{ from, to {{ opacity: 0 }} }}
      @keyframes grow {{ from {{ transform: scaleX(0) }} to {{ transform: scaleX(1) }} }}
      {style}
      @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} .f {{ display: none; }} }}
    </style>
  </defs>
  <rect width="{w}" height="{h}" rx="16" fill="url(#bg)"/>
  <rect width="{w}" height="{h}" rx="16" fill="url(#grid)"/>
  <rect width="{w}" height="{h}" rx="16" fill="url(#glow)"/>
  <rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="15.5" fill="none" stroke="#FFFFFF" stroke-opacity="0.07"/>
{body}
</svg>
"""


def header(title, right=""):
    r = (f'<circle class="live" cx="{488 - len(right)*7.3 - 12:.0f}" cy="40" r="4" fill="{GOLD}"/>'
         f'<text x="488" y="44" class="m" font-size="12" fill="{DIM}" text-anchor="end">{right}</text>') if right else ""
    return (f'  <text x="32" y="45" class="m" font-size="13" fill="{BLUE}" letter-spacing="2">{escape(title)}</text>\n'
            f'  <rect x="32" y="58" width="36" height="2.5" rx="1.2" fill="url(#gold)"/>\n  {r}')


def fmt(n):
    return f"{n:,}"


def stats_svg(s):
    tiles = [
        ("Contributions", s["contributions"], True),
        ("Active days", s["active_days"], False),
        ("Best day", s["best_day"], False),
        ("Current streak", s["current_streak"], False),
        ("Longest streak", s["longest_streak"], False),
        ("Repositories", s["repos"], False),
    ]
    steps, step_t = 12, 0.07
    out = []
    for i, (label, value, hero) in enumerate(tiles):
        x = 32 + (i % 3) * 160
        y = 112 + (i // 3) * 82
        base = 0.25 + i * 0.12
        color = "url(#gold)" if hero else TEXT
        # count-up: short-lived frames, then the real number (which is what shows without animation)
        frames = []
        for j in range(1, steps):
            v = round(value * (1 - (1 - j / steps) ** 3))
            frames.append(f'<text class="s f" x="{x}" y="{y}" font-size="34" font-weight="700" fill="{color}" opacity="0" '
                          f'style="animation: flash {step_t}s linear {base + j*step_t:.2f}s">{fmt(v)}</text>')
        final_at = base + steps * step_t
        out.append(f'''  <g style="animation: rise .6s ease-out {base:.2f}s backwards">
    {"".join(frames)}
    <text class="s" x="{x}" y="{y}" font-size="34" font-weight="700" fill="{color}" style="animation: hide {final_at:.2f}s linear">{fmt(value)}</text>
    <text class="s" x="{x+1}" y="{y+24}" font-size="14" fill="{MUTED}">{label}</text>
  </g>''')
    body = header("ACTIVITY · LAST 12 MONTHS", "updated daily") + "\n" + "\n".join(out)
    return frame(520, 280, body)


def languages_svg(s):
    rows = []
    x0, bar_w = 168, 252
    for i, (name, pct, color) in enumerate(s["languages"]):
        y = 104 + i * 36
        d = 0.3 + i * 0.12
        w = max(bar_w * pct / 100, 4)
        rows.append(f'''  <g style="animation: rise .5s ease-out {d:.2f}s backwards">
    <circle cx="38" cy="{y-5}" r="5" fill="{color}"/>
    <text class="s" x="52" y="{y}" font-size="15" fill="{TEXT}">{escape(name)}</text>
    <rect x="{x0}" y="{y-11}" width="{bar_w}" height="8" rx="4" fill="#FFFFFF" fill-opacity="0.06"/>
    <rect x="{x0}" y="{y-11}" width="{w:.1f}" height="8" rx="4" fill="url(#gold)"
          style="transform-box: fill-box; transform-origin: left center; animation: grow 1.1s cubic-bezier(.2,.8,.2,1) {d+.1:.2f}s backwards"/>
    <text class="m" x="488" y="{y}" font-size="13" fill="{MUTED}" text-anchor="end">{pct:.1f}%</text>
  </g>''')
    body = header("TOP LANGUAGES · CODE") + "\n" + "\n".join(rows)
    return frame(520, 280, body)


PHRASES = [
    "Building AI agents for law firms",
    "Automating contracts with AI",
    "Shipping websites in UZ · RU · EN",
    "Turning legal work into software",
]


def typing_svg():
    fs, cw, x0, W, H = 20, 12.0, 44, 640, 40  # textLength below pins every glyph to exactly cw
    type_t, hold, erase_t, gap = 0.06, 1.9, 0.025, 0.4
    # build the timeline as (time, width) per phrase
    t, plans = 0.0, []
    for p in PHRASES:
        n, ev = len(p), []
        for i in range(1, n + 1):
            ev.append((t + i * type_t, i))
        t += n * type_t + hold
        for i in range(n - 1, -1, -1):
            t += erase_t
            ev.append((t, i))
        t += gap
        plans.append(ev)
    total = t

    def anim(attr, events, scale, offset=0.0, default=0):
        pts = [(0.0, default)] + [(tt, v) for tt, v in events]
        kt = ";".join(f"{min(tt/total, 1):.5f}" for tt, _ in pts)
        vals = ";".join(f"{offset + v*scale:.1f}" for _, v in pts)
        return f'<animate attributeName="{attr}" dur="{total:.2f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{vals}"/>'

    clips, texts = [], []
    for k, (p, ev) in enumerate(zip(PHRASES, plans)):
        static_w = len(p) * cw if k == 0 else 0  # without SMIL, show the first phrase
        clips.append(f'<clipPath id="c{k}"><rect x="{x0}" y="0" height="{H}" width="{static_w:.1f}">{anim("width", ev, cw)}</rect></clipPath>')
        texts.append(f'<text x="{x0}" y="27" textLength="{len(p)*cw:.1f}" lengthAdjust="spacing" clip-path="url(#c{k})" fill="{GOLD2}">{escape(p)}</text>')
    cursor_ev = sorted(e for ev in plans for e in ev)
    cursor = (f'<rect x="{x0 + len(PHRASES[0])*cw + 2:.1f}" y="10" width="10" height="22" rx="1.5" fill="{BLUE}">'
              f'{anim("x", cursor_ev, cw, x0 + 2, 0)}'
              f'<animate attributeName="opacity" values="1;0" dur="1s" repeatCount="indefinite" calcMode="discrete"/></rect>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family='{MONO}' font-size="{fs}">
  <defs>{"".join(clips)}</defs>
  <text x="14" y="27" fill="{BLUE}">&gt;</text>
  {"".join(texts)}
  {cursor}
</svg>
"""


def main():
    mode, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    if mode == "typing":
        open(os.path.join(out, "typing.svg"), "w").write(typing_svg())
    elif mode == "snapshot":
        json.dump(snapshot(), open(os.path.join(out, "snapshot.json"), "w"), indent=2)
    elif mode == "stats":
        here = os.path.dirname(os.path.abspath(__file__))
        snap = json.load(open(os.path.join(here, "..", "data", "snapshot.json")))
        s = summarize(fetch(), snap)
        open(os.path.join(out, "stats.svg"), "w").write(stats_svg(s))
        open(os.path.join(out, "languages.svg"), "w").write(languages_svg(s))
        print(json.dumps({k: v for k, v in s.items()}, default=str))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
