"""Rebuild the animated profile art with live GitHub data.

    assets/portrait.svg        particles morphing between a face and two charts
    assets/portrait-still.svg  just the face, for people who prefer reduced motion
    assets/info.svg            terminal card with live stats
    assets/city.svg            one building per day of contributions

Standard library only. Run locally with `python scripts/build_card.py`,
or let .github/workflows/update-card.yml run it every day.
"""
import json
import math
import os
import random
import re
import urllib.parse
import urllib.request
from datetime import date, datetime
from html import escape
from pathlib import Path

USER = "aaravxsingh15"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
MONO = "ui-monospace,SFMono-Regular,'Cascadia Mono',Consolas,'DejaVu Sans Mono',monospace"
BG, LINE, TEXT, DIM = "#070b12", "#263041", "#e6edf3", "#66738a"
GREEN, BLUE, AMBER = "#7ee787", "#79c0ff", "#ffa657"


# ---------------------------------------------------------------- live data

def get(url, accept="application/vnd.github+json"):
    headers = {"Accept": accept, "User-Agent": "profile-card"}
    if os.environ.get("GITHUB_TOKEN") and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode()


def api(path, **params):
    return json.loads(get(f"https://api.github.com/{path}?" + urllib.parse.urlencode(params)))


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


def fetch_days():
    """[(date, week, weekday, count)] from the public contribution calendar."""
    html = get(f"https://github.com/users/{USER}/contributions", "text/html")
    counts = {(int(d), int(w)): int(n.replace(",", "")) if n != "No" else 0 for d, w, n in
              re.findall(r'for="contribution-day-component-(\d+)-(\d+)"[^>]*>\s*(No|[\d,]+) contribution', html)}
    days = [(date.fromisoformat(iso), int(w), int(d), counts[int(d), int(w)]) for iso, d, w in
            re.findall(r'data-date="([\d-]+)"\s+id="contribution-day-component-(\d+)-(\d+)"', html)]
    if len(days) < 300:
        raise RuntimeError("Contribution calendar markup changed; keeping the previous city")
    return sorted(days)


# ---------------------------------------------------------------- helpers

def mix(a, b, t):
    pa, pb = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def ease(t):
    return t * t * (3 - 2 * t)


def uptime(since):
    today = date.today()
    months = (today.year - since.year) * 12 + today.month - since.month - (today.day < since.day)
    years, months = divmod(months, 12)
    parts = [f"{n} {unit}{'s' * (n != 1)}" for n, unit in ((years, "year"), (months, "month")) if n]
    return (", ".join(parts) or "under a month") + " on GitHub"


# ---------------------------------------------------------------- hero

H = 560
PORTRAIT_W, INFO_X, INFO_W = 452, 460, 500   # the two windows sit side by side in the README
CX, CY = 222, 292            # centre of the particle stage
LOOP = 22.0                  # seconds
# (phase start, phase end) in seconds; the gaps between them are the morphs.
CHAOS_END, FACE, MARKET, CHAOS_START = 2.5, (4.5, 12.0), (13.8, 16.8), 18.6


def lorenz(n):
    """n points along one Lorenz trajectory, centred and scaled to the stage."""
    x, y, z, dt, pts = 0.1, 0.0, 0.0, 0.004, []
    steps = 9000
    for i in range(steps + 1000):
        x, y, z = x + 10 * (y - x) * dt, y + (x * (28 - z) - y) * dt, z + (x * y - 8 / 3 * z) * dt
        if i >= 1000:
            pts.append((x * 7.6, y * 6.0, (25 - z) * 9.6))
    return [pts[int(i * steps / n)] for i in range(n)]


def candles(n_up, n_down, rng):
    """Points filling a candlestick chart. Green particles become up candles, the rest down."""
    price, sticks = 0.0, []
    for i in range(13):
        move = [62, -38, 74, -52, 58, 70, -60, -34, 84, 46, -56, 78, 64][i]
        sticks.append((CX - 186 + i * 31, price, price - move, move > 0))
        price -= move
    shift = CY - price / 2
    def fill(group, n):
        area = [abs(a - b) + 12 for _, a, b, _ in group]
        out = []
        for k in range(n):
            pick, acc = (k + .5) / n * sum(area), 0
            for (x, a, b, _), s in zip(group, area):
                acc += s
                if pick <= acc:
                    break
            lo, hi = sorted((a, b))
            if rng.random() < .16:
                out.append((x + 8, shift + rng.uniform(lo - 16, hi + 16)))
            else:
                out.append((x + rng.uniform(0, 17), shift + rng.uniform(lo, hi)))
        return out
    return fill([s for s in sticks if s[3]], n_up), fill([s for s in sticks if not s[3]], n_down)


# Each ASCII character as a few filled bars, relative to its left baseline.
# One filled path per colour animates at ~57 fps; 1,600 separate <text> nodes managed 13.
SHAPES = {".": "h2v2h-2z", ":": "h2v2h-2zm0-4h2v2h-2z", "-": "h5v1h-5z", "=": "h5v1h-5zm0-3h5v1h-5z",
          "+": "h5v1h-5zm2-2h1v5h-1z", "*": "h5v1h-5zm1-2h3v5h-3z", "#": "h6v1h-6zm0-3h6v1h-6zm1-2h1v7h-1zm3 0h1v7h-1z",
          "%": "h2v2h-2zm4-6h2v2h-2zm-2 1h2v6h-2z", "@": "h6v2h-6zm0-5h6v4h-6z"}
SHADES = 6


def particles(animate):
    rng = random.Random(15)
    art = (ASSETS / "portrait.txt").read_text(encoding="utf-8").splitlines()
    cw, lh = 6.25, 11.6
    left, top = CX - 32 * cw, CY - len(art) * lh / 2 + 9
    dots = []
    for r, row in enumerate(art):
        for c, ch in enumerate(row):
            if ch != " ":
                hue = min(1, max(0, (r / len(art)) * .75 + (c / 64) * .25 + rng.uniform(-.12, .12)))
                dots.append([hue, left + c * cw, top + r * lh, ch])
    dots.sort()
    n = len(dots)
    chaos = lorenz(n)
    n_up = n * 62 // 100
    up, down = candles(n_up, n - n_up, rng)
    market = up + down

    # Key times shared by every particle: dense while moving, one pair per hold.
    times = [i * CHAOS_END / 4 for i in range(5)]
    times += [CHAOS_END + (FACE[0] - CHAOS_END) * k / 5 for k in range(1, 6)] + [FACE[1]]
    times += [FACE[1] + (MARKET[0] - FACE[1]) * k / 5 for k in range(1, 6)] + [MARKET[1]]
    times += [MARKET[1] + (CHAOS_START - MARKET[1]) * k / 5 for k in range(1, 6)]
    times += [CHAOS_START + (LOOP - CHAOS_START) * k / 5 for k in range(1, 6)]
    key_times = ";".join(f"{t / LOOP:.4f}".rstrip("0").rstrip(".") or "0" for t in times)

    def spin(p, t):
        # One whole turn per loop, so there is no seam. It opens with both wings facing out.
        a = 2 * math.pi * (t - .6) / LOOP - math.pi / 4
        depth = p[0] * math.sin(a) + p[1] * math.cos(a)
        k = 1 + depth / 900
        return CX + (p[0] * math.cos(a) - p[1] * math.sin(a)) * k, CY + p[2] * k

    def blend(a, b, t, swirl):
        e = ease(t)
        x, y = a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e
        ang = swirl * math.sin(math.pi * t)
        dx, dy = x - CX, y - CY
        return CX + dx * math.cos(ang) - dy * math.sin(ang), CY + dx * math.sin(ang) + dy * math.cos(ang)

    groups = {}
    ramp = ".:-=+*#%@"
    for i, (hue, fx, fy, ch) in enumerate(dots):
        light = ramp.index(ch) / 8
        hue = round(hue * SHADES) / SHADES  # few colours, so few paths
        col = mix(GREEN, BLUE, hue * 2) if hue < .5 else mix(BLUE, AMBER, hue * 2 - 1)
        col = mix(mix(BG, col, .5 + .5 * light), "#ffffff", .45 * light ** 2)
        face, sw = (fx, fy), rng.uniform(.3, 1.1)
        path = []
        for t in times if animate else [FACE[0]]:
            if t <= CHAOS_END or t >= CHAOS_START:
                p = spin(chaos[i], t)
            elif t <= FACE[0]:
                p = blend(spin(chaos[i], t), face, (t - CHAOS_END) / (FACE[0] - CHAOS_END), sw)
            elif t <= FACE[1]:
                p = face
            elif t <= MARKET[0]:
                p = blend(face, market[i], (t - FACE[1]) / (MARKET[0] - FACE[1]), -sw)
            elif t <= MARKET[1]:
                p = market[i]
            else:
                p = blend(market[i], spin(chaos[i], t), (t - MARKET[1]) / (CHAOS_START - MARKET[1]), sw)
            # Keep stray particles on the stage.
            path.append(f"M{min(438, max(6, p[0])):.0f} {min(538, max(44, p[1])) - 3:.0f}{SHAPES[ch]}")
        groups.setdefault(col, []).append(path)
    out = []
    for col, paths in groups.items():
        frames = ["".join(f) for f in zip(*paths)]
        move = (f'<animate attributeName="d" dur="{LOOP:g}s" repeatCount="indefinite" keyTimes="{key_times}" '
                f'values="{";".join(frames)}"/>') if animate else ""
        out.append(f'<path d="{frames[0]}" fill="{col}">{move}</path>')
    return out


def info_lines(s):
    return [
        ("kv", "Host", "JIIT Noida, class of 2029"),
        ("kv", "Kernel", "B.Tech, Mathematics & Computing"),
        ("kv", "Uptime", uptime(s["created"])),
        ("kv", "Mode", "build, learn, ship"),
        ("gap",),
        ("kv", "Languages", "Python, TypeScript, C++, Java"),
        ("kv", "Stack.ML", "PyTorch, scikit-learn, YOLOv8"),
        ("kv", "Stack.Web", "FastAPI, Next.js, PostgreSQL"),
        ("kv", "Focus.Now", "ML systems, LLM tooling"),
        ("kv", "Focus.Next", "Quantitative finance"),
        ("gap",),
        ("head", "Merged upstream"),
        ("kv", "Microsoft", "PyRIT #2446"),
        ("kv", "Hugging Face", "huggingface_hub #4622"),
        ("gap",),
        ("head", "Live stats"),
        ("kv", "Repos", f"{s['repos']:,}"),
        ("kv", "Commits", f"{s['commits']:,}"),
        ("kv", "PRs merged upstream", f"{s['merged']:,}"),
        # Shown only once there is something to show.
        *([("kv", "Stars", f"{s['stars']:,}")] if s["stars"] else []),
        ("kv", "Followers", f"{s['followers']:,}"),
    ]


def window(x, width, title, css, body):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} 0 {width} {H}" width="{width}" height="{H}" role="img" aria-labelledby="t">',
        f'<title id="t">{title}</title>',
        f"<style>text{{font-family:{MONO};font-size:13px}}{css}</style>",
        f'<rect x="{x + .5}" y=".5" width="{width - 1}" height="{H - 1}" rx="12" fill="{BG}" stroke="{LINE}"/>',
        *body, "</svg>", ""])


def portrait(animate):
    body = [
        f'<defs><radialGradient id="g"><stop stop-color="#16324f" stop-opacity=".75"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient></defs>',
        f'<ellipse cx="{CX}" cy="{CY}" rx="215" ry="245" fill="url(#g)"/>',
        *(f'<circle cx="{22 + i * 18}" cy="21" r="5.5" fill="{f}"/>' for i, f in enumerate(("#ff5f57", "#febc2e", "#28c840"))),
        *particles(animate),
    ]
    if animate:
        # Captions follow the morph: each fades in while its shape is on stage.
        for text, spans in (("dx/dt = \u03c3(y \u2212 x)   // chaos", [(0, CHAOS_END), (CHAOS_START, LOOP)]),
                            ("human.render()   // me", [FACE]),
                            ("market.simulate()   // quant", [MARKET])):
            marks = []
            for a, b in spans:
                marks += [(a - .4, 0)] * (a > 0) + [(a, 1), (b, 1)] + [(b + .4, 0)] * (b < LOOP)
            marks = [(0, 0)] * (marks[0][0] > 0) + marks + [(LOOP, 0)] * (marks[-1][0] < LOOP)
            body.append(f'<text x="{CX}" y="548" text-anchor="middle" fill="{DIM}" opacity="0">{escape(text)}'
                        f'<animate attributeName="opacity" dur="{LOOP:g}s" repeatCount="indefinite" '
                        f'keyTimes="{";".join(f"{t / LOOP:.4f}" for t, _ in marks)}" values="{";".join(str(v) for _, v in marks)}"/></text>')
    return window(0, PORTRAIT_W, "ASCII portrait of Aarav Singh made of particles that morph into a Lorenz attractor and a candlestick chart", "", body)


def info(stats):
    cols, cw, lh, ix = 58, 7.8, 18.6, 484

    # textLength pins every run to the grid whichever monospace font is installed.
    def run(x, y, text, cls):
        return (f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" textLength="{len(text) * cw:.1f}" '
                f'lengthAdjust="spacingAndGlyphs" xml:space="preserve">{escape(text)}</text>')

    css = f""".k{{fill:{AMBER}}}.v{{fill:#a5d6ff}}.d{{fill:#39445a}}.h{{fill:{GREEN};font-weight:700}}.n{{font-size:58px;font-weight:800}}
@keyframes in{{from{{opacity:0;transform:translateX(14px)}}}}
.r{{animation:in .45s cubic-bezier(.2,.8,.2,1) backwards}}
@keyframes ga{{0%,91%,97%,100%{{transform:none;opacity:0}}92%{{transform:translate(-5px,1px);opacity:.9}}94%{{transform:translate(4px,-2px);opacity:.9}}96%{{transform:translate(-2px,2px);opacity:.9}}}}
@keyframes gb{{0%,91%,97%,100%{{transform:none;opacity:0}}92%{{transform:translate(5px,-1px);opacity:.9}}94%{{transform:translate(-4px,2px);opacity:.9}}96%{{transform:translate(3px,-1px);opacity:.9}}}}
.ga,.gb{{opacity:0;animation:ga 7s infinite}}.gb{{animation-name:gb}}
@keyframes blink{{50%{{opacity:0}}}}.cur{{animation:blink 1.1s steps(1) infinite}}
@media(prefers-reduced-motion:reduce){{.r,.ga,.gb,.cur{{animation:none}}}}"""
    body = [f'<defs><linearGradient id="n"><stop stop-color="{GREEN}"/><stop offset=".5" stop-color="{BLUE}"/><stop offset="1" stop-color="{AMBER}"/></linearGradient></defs>']
    body += [f'<text x="{ix}" y="82" class="n {cls}" fill="{fill}" textLength="{34.5 * 11:.0f}" lengthAdjust="spacingAndGlyphs">AARAV SINGH</text>'
             for cls, fill in (("ga", "#ff4d6d"), ("gb", "#22e0ff"), ("", "url(#n)"))]
    rows = info_lines(stats)
    for i, item in enumerate(rows):
        y, row = 122 + i * lh, []
        if item[0] == "head":
            row = [run(ix, y, item[1], "h"), run(ix + (len(item[1]) + 1) * cw, y, "\u2500" * (cols - len(item[1]) - 1), "d")]
        elif item[0] == "kv":
            key, val = item[1] + ":", item[2]
            dots = cols - len(key) - len(val) - 2
            if dots < 1:
                raise ValueError(f"Line too long for the card: {key} {val}")
            row = [run(ix, y, key, "k"), run(ix + (len(key) + 1) * cw, y, "." * dots, "d"), run(ix + (cols - len(val)) * cw, y, val, "v")]
        if row:
            body.append(f'<g class="r" style="animation-delay:{.25 + i * .09:.2f}s">{"".join(row)}</g>')
    y = 122 + (len(rows) + .5) * lh
    body += [run(ix, y, "aarav@github ~ $", "h"), f'<rect class="cur" x="{ix + 17 * cw:.1f}" y="{y - 11:.1f}" width="8" height="14" fill="{TEXT}"/>']
    return window(INFO_X, INFO_W, "Aarav Singh: terminal card with live GitHub stats", css, body)


# ---------------------------------------------------------------- city

def city(days):
    cw, ch, tw, th, ox, oy = 960, 470, 13.6, 5.3, 104, 132
    total = sum(d[3] for d in days)
    best = max(days, key=lambda d: d[3])
    streak = longest = 0
    for d in days:
        streak = streak + 1 if d[3] else 0
        longest = max(longest, streak)
    peak = max(1, best[3])
    rng = random.Random(7)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cw} {ch}" width="{cw}" height="{ch}" role="img" aria-labelledby="t">',
        f'<title id="t">A night city where every building is one day of contributions: {total} in the last year</title>',
        f"<style>text{{font-family:{MONO}}}.b{{transform-box:fill-box;transform-origin:50% 100%;animation:up .9s cubic-bezier(.2,1.3,.4,1) backwards}}"
        "@keyframes up{from{transform:scaleY(0)}}.w{animation:w 6s infinite}@keyframes w{0%,70%,100%{opacity:0}76%{opacity:.75}}"
        ".s{animation:tw 4s infinite}@keyframes tw{50%{opacity:.15}}"
        "@media(prefers-reduced-motion:reduce){.b,.w,.s{animation:none}.w{opacity:0}}</style>",
        f'<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="{BG}"/><stop offset="1" stop-color="#0b1a2a"/></linearGradient></defs>',
        f'<rect x=".5" y=".5" width="{cw - 1}" height="{ch - 1}" rx="12" fill="url(#sky)" stroke="{LINE}"/>',
    ]
    for _ in range(70):
        x, y = rng.uniform(20, cw - 20), rng.uniform(14, 250)
        if x > 690 and y < 80:
            continue  # keep the stats readable
        out.append(f'<circle class="s" cx="{x:.0f}" cy="{y:.0f}" r="{rng.choice((.7, .9, 1.3))}" fill="#cfe3ff" style="animation-delay:-{rng.uniform(0, 4):.1f}s"/>')
    # Painter's order: far tiles first.
    for day, wk, wd, n in sorted(days, key=lambda d: (d[1] + d[2], d[1])):
        x, y = ox + (wk - wd) * tw + 6 * tw * .5, oy + (wk + wd) * th
        h = 3 if not n else 14 + 120 * math.sqrt(n / peak)
        t = math.sqrt(n / peak)
        base = "#152033" if not n else (mix("#1f7a4d", GREEN, t * 2) if t < .5 else mix(GREEN, AMBER, t * 2 - 1))
        a, b = tw * .9, th * .9
        def poly(pts, fill, extra=""):
            return f'<path d="M{" ".join(f"{px:.1f} {py:.1f}" for px, py in pts)}Z" fill="{fill}"{extra}/>'
        roof = [(x, y - h - b), (x + a, y - h), (x, y - h + b), (x - a, y - h)]
        left = [(x - a, y - h), (x, y - h + b), (x, y + b), (x - a, y)]
        right = [(x + a, y - h), (x, y - h + b), (x, y + b), (x + a, y)]
        shape = poly(left, mix(BG, base, .62)) + poly(right, mix(BG, base, .38)) + poly(roof, base)
        if not n:
            out.append(shape)
            continue
        for k in range(int((h - 8) // 9)):
            for side in (0, 1):
                if rng.random() < .6:
                    wx = x + (-.66 if side == 0 else .36) * a
                    wy = y - h + 9 + k * 9 + b * .4
                    shape += f'<path d="M{wx:.1f} {wy:.1f}h3.4v3.6h-3.4z" fill="#ffe9a8" opacity="{rng.uniform(.45, .95):.2f}"/>'
        # A wave of light rolls across the year.
        shape += poly(roof, "#dff6ff", f' class="w" style="animation-delay:{wk * .05 + 2:.2f}s"')
        out.append(f'<g class="b" style="animation-delay:{wk * .028 + wd * .02:.2f}s">{shape}</g>')
    out += [
        f'<text x="30" y="{ch - 74}" font-size="52" font-weight="800" fill="{TEXT}">{total:,}</text>',
        f'<text x="30" y="{ch - 48}" font-size="14" fill="{DIM}">contributions in the last year</text>',
        f'<text x="30" y="{ch - 26}" font-size="14" fill="{DIM}">one building per day</text>',
        f'<text x="{cw - 30}" y="44" font-size="14" text-anchor="end" fill="{DIM}">best day <tspan fill="{AMBER}" font-weight="700">{best[3]}</tspan> on {best[0].day} {best[0]:%b %Y}</text>',
        f'<text x="{cw - 30}" y="66" font-size="14" text-anchor="end" fill="{DIM}">longest streak <tspan fill="{GREEN}" font-weight="700">{longest}</tspan> days</text>',
    ]
    return "\n".join(out + ["</svg>", ""])


if __name__ == "__main__":
    stats, days = fetch_stats(), fetch_days()
    files = {"portrait": portrait(True), "portrait-still": portrait(False), "info": info(stats), "city": city(days)}
    for name, svg in files.items():
        (ASSETS / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
        print(f"{name}.svg {len(svg) // 1024} KB")
    print(stats)
