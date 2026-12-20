"""Fetch live GitHub stats and render assets/{dark,light,mobile}/stats.svg in the README card style.

Run locally:  GITHUB_TOKEN=$(gh auth token) python3 tools/build_stats.py
In CI the workflow passes GITHUB_TOKEN (or the optional STATS_TOKEN secret).
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

from build_assets import (C, M, MP, PAD, THEMES, W, adaptive, card, hline, measure, rect, svg, t, use_theme,
                          vline, write)

USER = os.environ.get("STATS_USER", "YOOSUF-HUB")
# Notebook bytes are mostly saved outputs, and markup inflates web repos; leave them out of the bar.
EXCLUDE_LANGS = {"Jupyter Notebook", "HTML", "CSS", "SCSS"}
TOP_LANGS = 6
# Third-party tooling checked into a repo, not authored code: API Sentinel carries 1.3 MB of scripts
# under .claude/skills and 275 bytes of its own JavaScript.
VENDORED = {("API-Sentinel-AI-", "JavaScript")}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      contributionCalendar { totalContributions }
    }
    pullRequests { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""


def fetch(token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "readme-stats-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def summarise(u):
    repos = u["repositories"]
    langs = {}
    for node in repos["nodes"]:
        for e in node["languages"]["edges"]:
            name = e["node"]["name"]
            if name not in EXCLUDE_LANGS and (node["name"], name) not in VENDORED:
                langs[name] = langs.get(name, 0) + e["size"]
    total = sum(langs.values()) or 1
    ranked = sorted(langs.items(), key=lambda kv: -kv[1])
    top = [(n, b / total) for n, b in ranked[:TOP_LANGS]]
    rest = 1 - sum(p for _, p in top)
    if rest > 0.005:
        top.append(("other", rest))
    cc = u["contributionsCollection"]
    return {
        "numbers": [
            ("Contributions", cc["contributionCalendar"]["totalContributions"], "past year"),
            ("Commits", cc["totalCommitContributions"], "past year"),
            ("Pull requests", u["pullRequests"]["totalCount"], "all time"),
            ("Stars", sum(n["stargazerCount"] for n in repos["nodes"]), f"across {repos['totalCount']} repos"),
        ],
        "langs": top,
    }


def ramp():
    """Greys for the language bar, strongest first, in the active theme."""
    dark = C["text"] == "#FFFFFF"
    return (["#FFFFFF", "#BDBDBD", "#8F8F8F", "#6B6B6B", "#505050", "#3C3C3C", "#2E2E2E"] if dark else
            ["#0A0A0A", "#4A4A4A", "#757575", "#989898", "#B4B4B4", "#CACACA", "#DCDCDC"])


def render(s, updated, mobile=False):
    w, pad, cols = (M, MP, 2) if mobile else (W, PAD, 4)
    cw, rh, b = w / cols, 112, []
    for i, (name, value, sub) in enumerate(s["numbers"]):
        x, y = (i % cols) * cw, (i // cols) * rh
        if i % cols:
            b.append(vline(round(x), y + 1, y + rh))
        b.append(t(x + pad - 2, y + 56, f"{value:,}", 40, "text", 400, ls=-.03))
        b.append(t(x + pad, y + 82, name, 14.5, "soft", 500))
        if i % cols == cols - 1:
            b.append(hline(y + rh, 1, w - 1))
    y = rh * (len(s["numbers"]) // cols)
    x, bw, greys = float(pad), w - 2 * pad, ramp()
    for i, (name, share) in enumerate(s["langs"]):
        b.append(f'<rect x="{x:.1f}" y="{y + 28}" width="{max(bw * share - 2, 1):.1f}" height="10" rx="2" '
                 f'fill="{greys[min(i, 6)]}"/>')
        x += bw * share
    lx, ly = pad, y + 66
    for i, (name, share) in enumerate(s["langs"]):
        pct = f"{share * 100:.0f}%" if share >= .01 else "<1%"
        need = 16 + measure(name + " ", 13.5, 500) + measure(pct, 13.5)
        if lx > pad and lx + need > w - pad:
            lx, ly = pad, ly + 25
        b.append(rect(lx, ly - 9, 9, 9, greys[min(i, 6)], "strong", 2))
        b.append(t(lx + 16, ly, name, 13.5, "soft", 500))
        b.append(t(lx + need, ly, pct, 13.5, "ter", anchor="end"))
        lx += need + 24
    ly += 32
    b.append(t(pad, ly, f"Contributions and commits: past year. Updated {updated}.", 12.5, "ter"))
    title = ("GitHub stats for " + USER + ": " +
             ", ".join(f"{v:,} {l.lower()} ({sub})" for l, v, sub in s["numbers"]) +
             ". Public code by language: " + ", ".join(f"{n} {p*100:.0f}%" for n, p in s["langs"]))
    H = ly + 24
    return svg(w, H, title, card(w, H) + "".join(b))


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Set GITHUB_TOKEN (locally: GITHUB_TOKEN=$(gh auth token) python3 tools/build_stats.py)")
    stats = summarise(fetch(token))
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for theme in THEMES:
        use_theme(theme)
        write(theme, "stats.svg", render(stats, updated))
    write("mobile", "stats.svg", adaptive(lambda: render(stats, updated, True)))
    print("wrote stats.svg:", stats)


if __name__ == "__main__":
    main()
