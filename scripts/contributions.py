"""Draws the last year of GitHub contributions as a city at night.

Every day is one window. The busier the day, the brighter its light.
Usage: GITHUB_TOKEN=... python3 scripts/contributions.py <github-username>
Writes assets/contributions.svg. Standard library only.
"""
import json, os, sys, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LETTERS = json.loads((ROOT / "scripts" / "letters.json").read_text())
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
W, H, CELL, X0, Y0 = 828, 238, 14.5, 30, 76
GLASS = {1: "#8a3fc4", 2: "#ff5fa2", 3: "#ff9d4d", 4: "#ffe27a"}
# walls, floor slab and the power line that runs down the whole building
BUILDING = (
    '<path d="M0 0h20v238h-20zM808 0h20v238h-20zM0 218h828v20h-828z" fill="#2a1050"/>'
    '<path d="M21.7 0v216M806.3 0v216M20 216.5h788" stroke="#1a1424" stroke-width="3.3"/>'
    '<path d="M20 219.7h788" stroke="#ff5fa2" stroke-width="3.3"/>'
    '<path d="M8 0v238" stroke="#120726" stroke-width="8.7"/><path d="M8 0v238" stroke="#5b2fa8" stroke-width="4"/>'
    '<path class="f" d="M8 -66.67v380" stroke="#ffe27a" stroke-width="4" stroke-linecap="round" stroke-dasharray="25.3 41.37"/>')
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date weekday contributionLevel}}}}}}"""


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": login})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise SystemExit(f"GitHub returned an error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def write(s, x, y, size, fill):
    k, out = size / 1000, []
    for c in s:
        w, d = LETTERS[c]
        if d:
            out.append(f'<path transform="translate({x:.1f} {y}) scale({k})" d="{d}"/>')
        x += w * k
    return f'<g fill="{fill}">{"".join(out)}</g>'


def render(cal, title=None):
    weeks, cols, months, empty, bars, seen = cal["weeks"][-53:], [], [], "", "", None
    for i, week in enumerate(weeks):
        x, tiles = X0 + i * CELL, ""
        for day in week["contributionDays"]:
            y, level = Y0 + day["weekday"] * CELL, LEVELS[day["contributionLevel"]]
            empty += f"M{x + 1:.1f} {y + 1:.1f}h12.1v12.1h-12.1z"
            if level:
                tiles += f'<rect x="{x + 1:.1f}" y="{y + 1:.1f}" width="12.1" height="12.1" rx="2" fill="{GLASS[level]}"/>'
                bars += f"M{x + 7.2:.1f} {y + 1:.1f}v12.1M{x + 1:.1f} {y + 7.2:.1f}h12.1"
        if tiles:
            cols.append(f'<g class="t" style="animation-delay:{.2 + (i * 37 % 53) * .04:.2f}s">{tiles}</g>')
        first = date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != seen:
            if seen is not None and i < len(weeks) - 2:
                months.append(write(first.strftime("%b"), x, 201, 13, "#d9a8ff"))
            seen = first.month
    total = cal["totalContributions"]
    title = title or f"{total:,} contribution{'' if total == 1 else 's'} in the last year"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{title}">'
        f"<title>{title}</title><style>@media (prefers-reduced-motion:no-preference){{"
        "@keyframes t{0%,30%{opacity:0}40%{opacity:1}55%{opacity:.3}100%{opacity:1}}"
        ".t{animation:t .5s backwards}@keyframes f{to{transform:translateY(66.67px)}}.f{animation:f .5s linear infinite}}</style>"
        f'<rect width="{W}" height="{H}" fill="#4c1b82"/><rect x="26" y="70" width="776" height="112" rx="6" fill="#2a1050"/><path d="{empty}" fill="#3d1a70"/>'
        f'{"".join(cols)}<path d="{bars}" stroke="#2a1050" stroke-width="1.3" opacity=".55"/>{"".join(months)}{write(title, X0 + 8, 46, 25, "#fff7e0")}{BUILDING}</svg>')


def main():
    cal = fetch(sys.argv[1], os.environ["GITHUB_TOKEN"])
    (ROOT / "assets" / "contributions.svg").write_text(render(cal))
    print(f"Drew {cal['totalContributions']} contributions")


if __name__ == "__main__":
    main()
