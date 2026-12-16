"""Rebuild the profile cards (assets/card-*.svg) with live GitHub stats.

Standard library only. Run locally with `python scripts/build_card.py`,
or let .github/workflows/update-card.yml run it every day.
"""
import json
import os
import urllib.parse
import urllib.request
from datetime import date, datetime
from html import escape
from pathlib import Path

USER = "aaravxsingh15"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
COLS = 62  # characters per line in the info column

THEMES = {
    "dark": dict(bg="#0d1117", bar="#161b22", line="#30363d", text="#e6edf3", dim="#6e7681",
                 key="#ffa657", val="#a5d6ff", head="#7ee787", art="#c9d1d9"),
    "light": dict(bg="#ffffff", bar="#f6f8fa", line="#d0d7de", text="#1f2328", dim="#818b98",
                  key="#953800", val="#0a3069", head="#116329", art="#32383f"),
}


def api(path, **params):
    url = f"https://api.github.com/{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-card"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)


def fetch_stats():
    user = api(f"users/{USER}")
    repos, page = [], 1
    while batch := api(f"users/{USER}/repos", per_page=100, page=page):
        repos += batch
        page += 1
    own = [r for r in repos if not r["fork"]]
    return {
        "created": datetime.fromisoformat(user["created_at"].replace("Z", "+00:00")).date(),
        "followers": user["followers"],
        "repos": len(own),
        "stars": sum(r["stargazers_count"] for r in own),
        "commits": api("search/commits", q=f"author:{USER}", per_page=1)["total_count"],
        # Only PRs merged into other people's projects.
        "merged": api("search/issues", q=f"author:{USER} type:pr is:merged -user:{USER}", per_page=1)["total_count"],
    }


def uptime(since):
    today = date.today()
    months = (today.year - since.year) * 12 + today.month - since.month - (today.day < since.day)
    years, months = divmod(months, 12)
    parts = [f"{n} {unit}{'s' * (n != 1)}" for n, unit in ((years, "year"), (months, "month")) if n]
    return (", ".join(parts) or "under a month") + " on GitHub"


def lines(s):
    """Each line is ('head', title) | ('kv', key, value) | ('gap',)."""
    return [
        ("head", "aarav@github"),
        ("kv", "Host", "JIIT Noida, class of 2029"),
        ("kv", "Kernel", "B.Tech, Mathematics & Computing"),
        ("kv", "Uptime", uptime(s["created"])),
        ("kv", "Mode", "build, learn, ship"),
        ("gap",),
        ("kv", "Languages.Main", "Python, TypeScript, C++"),
        ("kv", "Languages.Also", "Java, JavaScript, SQL"),
        ("kv", "Stack.ML", "PyTorch, scikit-learn, YOLOv8, OpenCV"),
        ("kv", "Stack.Web", "FastAPI, Next.js, PostgreSQL"),
        ("gap",),
        ("kv", "Focus.Now", "ML systems, LLM tooling"),
        ("kv", "Focus.Next", "Quantitative finance"),
        ("gap",),
        ("head", "Open source"),
        ("kv", "Merged.Microsoft", "PyRIT #2446"),
        ("kv", "Merged.HuggingFace", "huggingface_hub #4622"),
        ("gap",),
        ("head", "Contact"),
        ("kv", "GitHub", USER),
        ("kv", "LeetCode", "aarav6769"),
        ("gap",),
        ("head", "GitHub stats"),
        ("kv", "Repos", f"{s['repos']:,}"),
        ("kv", "Commits", f"{s['commits']:,}"),
        ("kv", "PRs merged upstream", f"{s['merged']:,}"),
        # Shown only once there is something to show.
        *([("kv", "Stars", f"{s['stars']:,}")] if s["stars"] else []),
        ("kv", "Followers", f"{s['followers']:,}"),
    ]


def render(theme, stats):
    c = THEMES[theme]
    art = (ASSETS / f"portrait-{theme}.txt").read_text(encoding="utf-8").splitlines()
    info = lines(stats)
    W, bar, pad = 960, 34, 24
    fs, cw, lh = 13, 7.8, 18.5
    afs, acw, alh = 10, 6.0, 11.4
    body = max(len(info) * lh, len(art) * alh)
    H = round(bar + pad * 2 + body)
    ix = W - pad - COLS * cw
    art_w = max(map(len, art)) * acw
    ax = pad + (ix - pad - 20 - art_w) / 2
    ay = bar + pad + (body - len(art) * alh) / 2 + afs
    iy = bar + pad + (body - len(info) * lh) / 2 + fs

    # textLength pins every run to the grid whichever monospace font is installed.
    def run(x, y, text, cls, width):
        return (f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" textLength="{len(text) * width:.1f}" '
                f'lengthAdjust="spacingAndGlyphs" xml:space="preserve">{escape(text)}</text>')

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t">',
        '<title id="t">Aarav Singh: terminal-style profile card with an ASCII portrait and live GitHub stats</title>',
        "<style>text{font-family:ui-monospace,SFMono-Regular,'Cascadia Mono',Consolas,'DejaVu Sans Mono',monospace;"
        f"font-size:{fs}px}}.a{{font-size:{afs}px;fill:{c['art']}}}.k{{fill:{c['key']}}}.v{{fill:{c['val']}}}"
        f".d{{fill:{c['dim']}}}.h{{fill:{c['head']};font-weight:700}}.t{{fill:{c['text']}}}</style>",
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="10" fill="{c["bg"]}" stroke="{c["line"]}"/>',
        f'<path d="M1 {bar}V11A10 10 0 0 1 11 1H{W - 11}A10 10 0 0 1 {W - 1} 11V{bar}Z" fill="{c["bar"]}"/>',
        f'<path d="M1 {bar}.5H{W - 1}" stroke="{c["line"]}"/>',
        *(f'<circle cx="{20 + i * 18}" cy="17" r="5.5" fill="{f}"/>' for i, f in enumerate(("#ff5f57", "#febc2e", "#28c840"))),
        run(W / 2 - 11 * cw, 21.5, "aarav@github: ~/profile", "d", cw),
    ]
    for i, row in enumerate(art):
        text = row.lstrip()
        if text:
            out.append(run(ax + (len(row) - len(text)) * acw, ay + i * alh, text, "a", acw))
    for i, item in enumerate(info):
        y = iy + i * lh
        if item[0] == "head":
            rule = "─" * (COLS - len(item[1]) - 1)
            out += [run(ix, y, item[1], "h", cw), run(ix + (len(item[1]) + 1) * cw, y, rule, "d", cw)]
        elif item[0] == "kv":
            key, val = item[1] + ":", item[2]
            dots = COLS - len(key) - len(val) - 2
            if dots < 1:
                raise ValueError(f"Line too long for the card: {key} {val}")
            out += [run(ix, y, key, "k", cw), run(ix + (len(key) + 1) * cw, y, "." * dots, "d", cw),
                    run(ix + (COLS - len(val)) * cw, y, val, "v", cw)]
    return "\n".join(out + ["</svg>", ""])


if __name__ == "__main__":
    stats = fetch_stats()
    for name in THEMES:
        (ASSETS / f"card-{name}.svg").write_text(render(name, stats), encoding="utf-8", newline="\n")
    print(stats)
