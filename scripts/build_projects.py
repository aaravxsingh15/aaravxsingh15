"""Draw the animated project cards (assets/p-*.svg). Run by hand after editing a card."""
import math
import random
from html import escape

from build_card import AMBER, ASSETS, BG, BLUE, DIM, GREEN, LINE, MONO, TEXT, mix

W, H = 480, 290
RED = "#ff6b81"


def greeks():
    """Black-Scholes gamma over spot and time to expiry, drawn as a wireframe."""
    def gamma(s, t):
        d = (math.log(s / 100) + .5 * .3 ** 2 * t) / (.3 * math.sqrt(t))
        return math.exp(-d * d / 2) / math.sqrt(2 * math.pi) / (s * .3 * math.sqrt(t))
    peak, out = gamma(100, .06), []
    def at(i, j):
        s, t = 60 + i * 2.5, .06 + .05 * j
        return 128 + i * 9.2 - j * 9, 92 + j * 7.5 - gamma(s, t) / peak * 72
    for j in range(13):
        pts = [at(i, j) for i in range(33)]
        d = "M" + " ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        out.append(f'<path d="{d}V200H{pts[0][0]:.1f}Z" fill="{BG}" opacity=".55"/><path d="{d}" fill="none" stroke="{mix(AMBER, BLUE, j / 12)}" stroke-width="1.2" opacity=".55"/>'
                   f'<path d="{d}" pathLength="100" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-dasharray="7 93" class="run" style="animation-delay:{j * .12:.2f}s"/>')
    return "".join(out), "@keyframes run{from{stroke-dashoffset:107}to{stroke-dashoffset:7}}.run{animation:run 3.2s linear infinite}"


def tail():
    out = []
    for i in range(45):
        z = (i - 22) / 7
        h, bad = 120 * math.exp(-z * z / 2) + (9 if z < -2.2 else 2), z < -1.65
        out.append(f'<rect class="{"t" if bad else "q"}" x="{24 + i * 9.7:.1f}" y="{172 - h:.1f}" width="7" height="{h:.1f}" rx="1.5" fill="{RED if bad else mix(BLUE, GREEN, i / 44)}" style="animation-delay:-{i * .09:.2f}s"/>')
    vx = 24 + 10.6 * 9.7
    out.append(f'<path d="M{vx} 44V176" stroke="{RED}" stroke-dasharray="4 4"/><text x="{vx - 8}" y="56" text-anchor="end" font-size="12" fill="{RED}">VaR 95%</text>')
    return "".join(out), (".q,.t{transform-box:fill-box;transform-origin:50% 100%}.q{animation:q 3s ease-in-out infinite}@keyframes q{50%{transform:scaleY(.9)}}"
                          ".t{animation:t 2.4s ease-in-out infinite}@keyframes t{50%{transform:scaleY(2.1)}}")


def globe():
    cx, cy, r, out = 240, 104, 76, []
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#0c2036" stroke="{BLUE}" stroke-width="1.5"/>')
    for k in (-.66, -.33, 0, .33, .66):
        out.append(f'<ellipse cx="{cx}" cy="{cy + k * r:.1f}" rx="{r * math.sqrt(1 - k * k):.1f}" ry="{6 * math.sqrt(1 - k * k):.1f}" fill="none" stroke="{BLUE}" opacity=".35"/>')
    # A meridian sweeping from limb to limb is a cosine, which ease-in-out follows closely.
    for k in range(6):
        out.append(f'<ellipse class="mer" cx="{cx}" cy="{cy}" rx="{r}" ry="{r}" fill="none" stroke="{GREEN}" vector-effect="non-scaling-stroke" opacity=".6" style="animation-delay:-{k * 2:.1f}s"/>')
    rng = random.Random(4)
    for i, (x, y) in enumerate(((212, 78), (268, 96), (232, 134), (284, 132), (196, 112))):
        c = (AMBER, RED, GREEN)[i % 3]
        out.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{c}"/><circle class="ping" cx="{x}" cy="{y}" r="17" fill="none" stroke="{c}" stroke-width="1.5" style="animation-delay:-{rng.uniform(0, 3):.1f}s"/>')
    out.append(f'<g class="orb"><ellipse cx="{cx}" cy="{cy}" rx="128" ry="26" fill="none" stroke="{DIM}" stroke-dasharray="2 6"/></g><circle r="4" fill="{TEXT}" class="sat"/>')
    for i, (x, y, t) in enumerate(((26, 50, "weather"), (26, 104, "seismic"), (26, 158, "transport"), (454, 50, "markets"), (454, 158, "news"))):
        out.append(f'<text x="{x}" y="{y}" font-size="12" fill="{DIM}" text-anchor="{"start" if x < 240 else "end"}">{t}</text>')
    return "".join(out), (f".mer{{transform-origin:{cx}px {cy}px;animation:mer 6s ease-in-out infinite alternate}}@keyframes mer{{from{{transform:scaleX(-1)}}to{{transform:scaleX(1)}}}}"
                          ".ping{transform-box:fill-box;transform-origin:50% 50%;animation:ping 3s ease-out infinite}@keyframes ping{from{transform:scale(.1);opacity:1}to{transform:scale(1);opacity:0}}"
                          f".sat{{offset-path:path('M{cx - 128} {cy}a128 26 0 1 0 256 0a128 26 0 1 0 -256 0');animation:sat 7s linear infinite}}@keyframes sat{{to{{offset-distance:100%}}}}")


def code():
    rng, out = random.Random(11), []
    for i in range(9):
        y, x = 34 + i * 17, 62 + (0, 16, 16, 32, 32, 16, 16, 32, 0)[i]
        out.append(f'<text x="44" y="{y + 7}" text-anchor="end" font-size="11" fill="#39445a">{38 + i}</text>')
        for _ in range(rng.randint(2, 4)):
            w = rng.randint(22, 62)
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="7" rx="3.5" fill="{rng.choice((BLUE, GREEN, AMBER, DIM))}" opacity=".5"/>')
            x += w + 8
    out.append(f'<rect class="hit" x="52" y="97" width="276" height="17" rx="4" fill="{GREEN}" fill-opacity=".16" stroke="{GREEN}"/>')
    out.append(f'<rect class="scan" x="52" y="26" width="276" height="3" rx="1.5" fill="{TEXT}"/>')
    out.append(f'<g class="ans"><path d="M330 105H356" stroke="{GREEN}"/><rect x="356" y="84" width="104" height="42" rx="8" fill="#0e1f1a" stroke="{GREEN}"/>'
               f'<text x="408" y="101" text-anchor="middle" font-size="11" fill="{DIM}">found at</text><text x="408" y="117" text-anchor="middle" font-size="12" font-weight="700" fill="{GREEN}">file.py:42</text></g>')
    return "".join(out), ("@keyframes scan{0%{transform:none;opacity:1}40%,92%{transform:translateY(78px);opacity:0}38%{transform:translateY(78px);opacity:1}93%{transform:none;opacity:0}100%{transform:none;opacity:1}}"
                          "@keyframes hit{0%,38%{opacity:0}42%,90%{opacity:1}95%,100%{opacity:0}}.scan{animation:scan 5s ease-in-out infinite}.hit,.ans{animation:hit 5s infinite}.ans{animation-delay:.25s;animation-fill-mode:backwards}")


def wifi():
    out = [f'<path d="M40 176L150 128H440L470 176Z" fill="#0d1a2b" stroke="{LINE}"/>',
           f'<rect x="58" y="122" width="44" height="14" rx="4" fill="{BLUE}"/><path d="M66 122V98M94 122V98" stroke="{BLUE}" stroke-width="3" stroke-linecap="round"/>']
    for k in range(5):
        out.append(f'<circle class="wave" cx="80" cy="106" r="330" fill="none" stroke="{mix(BLUE, GREEN, k / 4)}" stroke-width="2" vector-effect="non-scaling-stroke" style="animation-delay:-{k * .9:.1f}s"/>')
    rng, dots = random.Random(5), []
    def blob(x, y, rx, ry, n):
        for _ in range(n):
            a, q = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random())
            dots.append((x + rx * q * math.cos(a), y + ry * q * math.sin(a)))
    blob(0, -84, 9, 10, 26); blob(0, -52, 13, 22, 60); blob(-17, -50, 4, 20, 18); blob(17, -50, 4, 20, 18); blob(-7, -15, 5, 18, 24); blob(7, -15, 5, 18, 24)
    body = "".join(f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="1.5" fill="{mix(GREEN, AMBER, rng.random() * .8)}" style="animation-delay:-{rng.uniform(0, 2):.1f}s"/>' for x, y in dots)
    out.append(f'<g class="walk"><ellipse rx="26" ry="6" fill="{GREEN}" opacity=".18"/>{body}</g>')
    out.append(f'<text x="456" y="44" text-anchor="end" font-size="12" fill="{GREEN}">presence: yes</text><text x="456" y="61" text-anchor="end" font-size="12" fill="{DIM}">camera: none</text>')
    return "".join(out), ('.wave{transform-origin:80px 106px;animation:wave 4.5s linear infinite}@keyframes wave{from{transform:scale(.04);opacity:.9}to{transform:scale(1);opacity:0}}'
                          '.walk{transform:translate(290px,158px);animation:walk 8s ease-in-out infinite alternate}@keyframes walk{from{transform:translate(210px,158px)}to{transform:translate(385px,158px)}}'
                          '.dot{animation:dot 2s infinite}@keyframes dot{50%{opacity:.25}}')


def race():
    track = "M70 150C40 120 50 50 110 44C170 38 170 92 220 90C270 88 262 36 330 36C400 36 446 70 428 118C412 162 352 120 312 138C262 160 110 186 70 150Z"
    out = [f'<path d="{track}" fill="none" stroke="#1c2739" stroke-width="24"/><path d="{track}" fill="none" stroke="#3a4a63" stroke-width="1.5" stroke-dasharray="6 9"/>',
           f'<path d="{track}" pathLength="100" fill="none" stroke="{RED}" stroke-width="3" stroke-linecap="round" stroke-dasharray="14 86" class="trail"/>']
    for i, (c, name, dur, lag) in enumerate(((RED, "car 01", 6, 0), (BLUE, "car 02", 6.6, 1.1), (AMBER, "car 03", 7.1, 2.3))):
        out.append(f'<g class="car" style="animation-duration:{dur}s;animation-delay:-{lag}s"><rect x="-8" y="-4" width="16" height="8" rx="3" fill="{c}"/>'
                   f'<path d="M-15 -6V-12H-9M9 -12H15V-6M15 6V12H9M-9 12H-15V6" fill="none" stroke="{c}" stroke-width="1.5"/><text y="-17" text-anchor="middle" font-size="10" fill="{c}">{name}</text></g>')
    return "".join(out), (f".car{{offset-path:path('{track}');offset-rotate:0deg;animation:lap 6s linear infinite}}@keyframes lap{{to{{offset-distance:100%}}}}"
                          ".trail{animation:trail 6s linear infinite}@keyframes trail{from{stroke-dashoffset:14}to{stroke-dashoffset:-86}}")


CARDS = [
    ("autogreeks", "AutoGreeks", "Prices options portfolios, computes Greeks", "and stress-tests them.", "TypeScript", AMBER, greeks),
    ("tailrisk", "TAILRISK", "Shows how a portfolio behaves in a crash:", "VaR, expected shortfall, tail risk.", "TypeScript, Supabase", RED, tail),
    ("aether", "AETHER", "Weather, seismic, transport and market", "signals on one live world map.", "Python, FastAPI", BLUE, globe),
    ("hermes", "Hermes", "Ask a codebase anything. It answers with", "the exact file and line.", "Python, FastAPI, Next.js", GREEN, code),
    ("wivision", "WiVision", "Senses people through Wi-Fi, no camera.", "Prototype on synthetic data.", "Python, TypeScript", GREEN, wifi),
    ("racevision", "RaceVision AI", "Tracks Formula 1 cars in race footage and", "maps trajectories and overtakes.", "YOLOv8, OpenCV", RED, race),
]

if __name__ == "__main__":
    for slug, name, l1, l2, tech, accent, art in CARDS:
        body, css = art()
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t"><title id="t">{escape(f"{name}: {l1} {l2} {tech}")}</title>'
               f"<style>text{{font-family:{MONO}}}{css}@media(prefers-reduced-motion:reduce){{*{{animation-play-state:paused!important}}}}</style>"
               f'<defs><clipPath id="c"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12"/></clipPath><radialGradient id="g" cy=".3"><stop stop-color="{accent}" stop-opacity=".16"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient></defs>'
               f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{BG}" stroke="{LINE}"/><g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="url(#g)"/>{body}'
               f'<rect y="188" width="{W}" height="102" fill="#0b111b"/><path d="M0 188H{W}" stroke="{LINE}"/></g>'
               f'<text x="22" y="220" font-size="21" font-weight="800" fill="{TEXT}">{name}</text><text x="{W - 22}" y="219" text-anchor="end" font-size="12" fill="{accent}">{tech}</text>'
               f'<text x="22" y="246" font-size="14" fill="#a9b4c6">{l1}</text><text x="22" y="266" font-size="14" fill="#a9b4c6">{l2}</text></svg>\n')
        (ASSETS / f"p-{slug}.svg").write_text(svg, encoding="utf-8", newline="\n")
        print(slug, len(svg) // 1024, "KB")
