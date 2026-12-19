#!/usr/bin/env python3
"""Build the small stats card shown in the profile README.

    python3 scripts/build_cards.py stats <out_dir>   # stats-dark.svg + stats-light.svg (needs GITHUB_TOKEN)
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

# GitHub's own UI colours, so the card looks like part of the page
THEMES = {
    "dark": {"bg": "#0d1117", "border": "#30363d", "text": "#e6edf3", "muted": "#9198a1", "track": "#21262d"},
    "light": {"bg": "#ffffff", "border": "#d1d9e0", "text": "#1f2328", "muted": "#59636e", "track": "#eff2f5"},
}
FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif'

# Markup/config languages left out of the language bar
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
    langs = {n: (v["bytes"], v["color"]) for n, v in snap["languages"].items() if n not in NOT_CODE}
    total = sum(s for s, _ in langs.values()) or 1
    top = [(n, s / total * 100, c) for n, (s, c) in sorted(langs.items(), key=lambda kv: -kv[1][0])]
    top = [t for t in top if t[1] >= 1][:5]
    return {
        "contributions": cal["totalContributions"],
        "active_days": sum(1 for c in counts if c),
        "longest_streak": longest,
        "repos": snap["repos"],
        "languages": top,
    }


def card(s, theme):
    t = THEMES[theme]
    W, H, pad = 840, 156, 24
    stats = [
        (f"{s['contributions']:,}", "contributions in the last year"),
        (str(s["active_days"]), "active days"),
        (f"{s['longest_streak']} days", "longest streak"),
        (str(s["repos"]), "repositories"),
    ]
    col = (W - 2 * pad) / len(stats)
    out = []
    for i, (num, label) in enumerate(stats):
        x = pad + i * col
        out.append(f'<text x="{x:.0f}" y="52" font-size="22" font-weight="600" fill="{t["text"]}">{num}</text>'
                   f'<text x="{x:.0f}" y="74" font-size="13" fill="{t["muted"]}">{label}</text>')
    # language bar, same idea as the one in a repo's sidebar
    bar_w, x = W - 2 * pad, float(pad)
    out.append(f'<clipPath id="bar"><rect x="{pad}" y="98" width="{bar_w}" height="8" rx="4"/></clipPath>')
    out.append(f'<g clip-path="url(#bar)"><rect x="{pad}" y="98" width="{bar_w}" height="8" fill="{t["track"]}"/>')
    shown = sum(p for _, p, _ in s["languages"]) or 100
    for i, (_, pct, color) in enumerate(s["languages"]):
        w = bar_w * pct / shown
        gap = 2 if i < len(s["languages"]) - 1 else 0  # GitHub's bar has a small gap between languages
        out.append(f'<rect x="{x:.1f}" y="98" width="{w - gap:.1f}" height="8" fill="{color}"/>')
        x += w
    out.append("</g>")
    lx = pad
    for name, pct, color in s["languages"]:
        out.append(f'<circle cx="{lx + 4}" cy="129" r="4" fill="{color}"/>'
                   f'<text x="{lx + 14}" y="133" font-size="12" fill="{t["text"]}" font-weight="600">{escape(name)}'
                   f'<tspan fill="{t["muted"]}" font-weight="400"> {pct:.1f}%</tspan></text>')
        lx += 14 + len(name) * 7.4 + 52
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family=\'{FONT}\' role="img" aria-label="GitHub stats">'
            f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="6" fill="{t["bg"]}" stroke="{t["border"]}"/>'
            + "".join(out) + "</svg>\n")


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    mode, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    if mode == "snapshot":
        json.dump(snapshot(), open(os.path.join(out, "snapshot.json"), "w"), indent=2)
    elif mode == "stats":
        here = os.path.dirname(os.path.abspath(__file__))
        snap = json.load(open(os.path.join(here, "..", "data", "snapshot.json")))
        s = summarize(gql(QUERY, {"login": USER}), snap)
        for theme in THEMES:
            open(os.path.join(out, f"stats-{theme}.svg"), "w").write(card(s, theme))
        print(json.dumps(s))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
