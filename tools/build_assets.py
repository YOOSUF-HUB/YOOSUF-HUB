"""Generate the profile README SVG cards: a monochrome pixel identity.

Run:  python3 tools/build_assets.py      (standard library only)
Edit the content blocks (NAME, TAGLINE, INTERESTS, PROJECTS, LINKS) and re-run.
Add --readme to rewrite README.md as well, so its alt text and links follow the content here.

Output:
  assets/dark/, assets/light/   846px desktop cards (GitHub's profile column, so pixels land 1:1)
  assets/mobile/                400px phone layouts; one file that follows the device theme itself

Why mobile files are not split by theme: when a visitor forces a theme, GitHub rewrites the whole
media attribute of any <source> that mentions prefers-color-scheme. A "max-width and light" source
would lose its width condition and be served to desktops. So phone sources only test the width.

Design system: greys only (r = g = b). Shapes sit on a 4px grid (3px on phones). Fades are ordered
(Bayer) dithering, never gradients or opacity. Figtree for reading, JetBrains Mono for small labels,
both subset and embedded (tools/fonts, SIL OFL). Only the project showcase moves: CSS animation inside
the SVG, which GitHub plays. Visitors who prefer reduced motion get a still index of all projects.
"""
import base64
import json
import math
import random
import sys
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "assets"
FONTS = ROOT / "fonts"
METRICS = json.loads((FONTS / "metrics.json").read_text())
FIGTREE = base64.b64encode((FONTS / "figtree-subset.woff2").read_bytes()).decode()
MONO = base64.b64encode((FONTS / "jetbrains-mono-subset.woff2").read_bytes()).decode()

# ── tokens ───────────────────────────────────────────────────────────────
# bg card   line borders   strong brighter edges   track faint pixels
# text primary   soft body   sec captions   ter labels (all four pass 4.5:1 on bg)
# both: one grey that reads on either page background, for transparent phone strips
THEMES = {
    "dark": dict(bg="#0A0A0A", line="#2E2E2E", strong="#555555", track="#242424",
                 text="#FFFFFF", soft="#C8C8C8", sec="#A0A0A0", ter="#808080", both="#7A7A7A"),
    "light": dict(bg="#FFFFFF", line="#D6D6D6", strong="#A0A0A0", track="#E6E6E6",
                  text="#0A0A0A", soft="#2E2E2E", sec="#555555", ter="#707070", both="#7A7A7A"),
}
C = dict(THEMES["dark"])  # active palette; use_theme() switches it

W, M = 846, 400  # desktop and phone card widths
PAD, MP = 28, 20 # inner padding, desktop and phone
PX, MPX = 4, 3   # pixel size, desktop and phone

SANS = "Figtree,'Helvetica Neue',Arial,sans-serif"
MONOS = "'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

# ── content ──────────────────────────────────────────────────────────────
NAME = "Yoosuf Ahamed"
TAGLINE = ("Building intelligent systems,", "one experiment at a time.")
EDU = "SLIIT · Data Science"
DEGREE = "BSc (Hons) in Information Technology, Data Science, SLIIT"

INTERESTS = [("AI Engineering", "chip"), ("Agentic AI", "bot"), ("Machine Learning", "fit"),
             ("Data Science", "bars"), ("RAG", "find"), ("LLM Applications", "chat")]

# (slug, repository, name, tab label, one line, technologies, credit); checked against each repository 2026-12-20.
# The credit is shown beside the counter; Citetax, SkillPath, Biome and AVJNS were built as a team.
PROJECTS = [
    ("open-analyst", "Open-Analyst", "Open Analyst", "Open Analyst",
     "Upload a CSV or Excel file, check its quality, and run analyses with charts.",
     ("Python", "FastAPI", "DuckDB", "React", "TypeScript"), ""),
    ("citetax", "citetax", "Citetax", "Citetax",
     "Answers Sri Lankan income tax questions and cites the law behind each figure.",
     ("Python", "FastAPI", "pgvector", "Next.js"), "Team project"),
    ("api-sentinel", "API-Sentinel-AI-", "API Sentinel AI", "API Sentinel",
     "An agentic RAG reviewer that scores API docs for security and quality.",
     ("LangGraph", "FastAPI", "pgvector", "Next.js"), ""),
    ("skillpath", "skillpath", "SkillPath", "SkillPath",
     "Suggests developer roles that fit your skills, learned from survey data.",
     ("scikit-learn", "FastAPI", "React", "TypeScript"), "Team project"),
    ("mcp-pm", "AI-Project-Manager-MCP-Server", "AI Project Manager MCP Server", "MCP Server",
     "Gives Claude Desktop safe, predefined tools for a project database.",
     ("Python", "FastMCP", "SQLite"), ""),
    ("biome", "biome", "Biome", "Biome",
     "Turns NASA Earth data into drought, flood and landslide alerts for Sri Lanka.",
     ("Python", "xarray", "React"), "Team project"),
    ("avjns", "avjns", "AVJNS", "AVJNS",
     "An anonymous multi-agent guide to legal information for victims in Sri Lanka.",
     ("FastAPI", "Groq", "Supabase", "Next.js"), "Team project"),
]
TAB_ROWS = (4, 3)         # link tabs per row under the showcase; must add up to len(PROJECTS)

HOLD, SWEEP = 6.0, 0.45   # showcase: seconds per project, and how long the pixel front takes to cross

LINKS = [  # (slug, label, href, alt)
    ("site", "yoosufahamed.com", "https://yoosufahamed.com", "Portfolio: yoosufahamed.com"),
    ("github", "YOOSUF-HUB", "https://github.com/YOOSUF-HUB", "GitHub: YOOSUF-HUB"),
    ("linkedin", "yoosuf-ahamed", "https://www.linkedin.com/in/yoosuf-ahamed/", "LinkedIn: yoosuf-ahamed"),
    ("email", "yahamed95@gmail.com", "mailto:yahamed95@gmail.com", "Email: yahamed95@gmail.com"),
]

# ── bitmaps: # primary, + secondary ──────────────────────────────────────
GLYPHS = {
    "Y": "##..## ##..## ##..## ##..## ###### .####. ..##.. ..##.. ..##.. ..##..",
    "O": ".####. ###### ##..## ##..## ##..## ##..## ##..## ##..## ###### .####.",
    "S": ".##### ###### ##.... ##.... #####. .##### ....## ....## ###### #####.",
    "U": "##..## ##..## ##..## ##..## ##..## ##..## ##..## ##..## ###### .####.",
    "F": "###### ###### ##.... ##.... #####. #####. ##.... ##.... ##.... ##....",
    "_": "...... ...... ...... ...... ...... ...... ...... ...... ###### ######",
}
SPRITES = {
    # interests, 12 x 12
    "chip": "...+..+..+.. ...+..+..+.. ..########.. ++#......#.. ..#.####.#++ ..#.#..#.#.. "
            "..#.#..#.#.. ++#.####.#.. ..#......#++ ..########.. ..+..+..+... ..+..+..+...",
    "bot": ".....++..... .....++..... ..########.. .##......##. .#........#. +#.##..##.#+ "
           "+#.##..##.#+ .#........#. .#..####..#. .##......##. ..########.. ............",
    "fit": "#.........++ #...+....##. #.......##.. #......##... #..+..##...+ #....##..... "
           "#...##...+.. #..##....... #.##...+.... ###......... #........... ############",
    "bars": "............ .........### .........### .........### .....###.### .....###.### "
            ".....###.### .....###.### .+++.###.### .+++.###.### .+++.###.### .+++.###.###",
    "find": "#######..... #.....##.... #.++..###... #.......#... #.+++.####.. #....##..##. "
            "#.++.#....#. #....#....#. #....##..##. #.....#####. #########.## ..........##",
    "chat": "############ #..........# #.++++.++..# #..........# #.+++.++++.# #..........# "
            "#.++..##...# #..........# ####..##### ...#..#.... ...#.#...... ...##.......",
    # projects, 16 x 16
    "open-analyst": "..............++ ............++.. ..........++.##. ........++...##. ......++.....##. ....++...##..##. "
                    "..++.....##..##. .........##..##. .....##..##..##. .....##..##..##. .##..##..##..##. .##..##..##..##. "
                    ".##..##..##..##. ................ ################ ................",
    "citetax": "..############.. ..#..........#.. ..#.++++++...#.. ..#..........#.. ..#.##....#..#.. ..#.##...#...#.. "
               "..#.....#....#.. ..#....#.....#.. ..#...#...##.#.. ..#..#....##.#.. ..#..........#.. ..#.++++++++.#.. "
               "..#..........#.. ..#.##..##.#.#.. ..##.##.##.###.. ................",
    "skillpath": "............###. ............#+#. ............###. .............#.. .............#.. .+++.....#####.. "
                 ".+.+.....#...... .+++....###..... ..+.....#+#..... ..+.....###..... ..+......#...... ..++++++.#...... "
                 ".........#...... .###.....#...... .#+#######...... .###............",
    "biome": "................ .....######..... ...##++....##... ..#+++++.....#.. ..#++++....+.#.. .#.+++....+++.#. "
             ".#..++...++++.#. .#...+....+++.#. .#.........+..#. .#..++........#. .#.++++......+#. ..#.+++++...+#.. "
             "..#..++++...+#.. ...##.++...##... .....######..... ................",
    "avjns": "................ .......##....... .......##....... ..############.. ..#....##....#.. .#.#...##...#.#. "
             ".#.#...##...#.#. #...#..##..#...# #...#..##..#...# #####..##..##### .+++...##...+++. .......##....... "
             ".......##....... .....######..... ....########.... ................",
    "api-sentinel": ".......##....... .....##++##..... ..###++++++###.. .##++++++++++##. .#++......++++#. "
                    ".#+........+++#. .#+.......#.++#. .#+......##.++#. .#+.#...##..++#. .##.##.##...+##. "
                    "..#..###...++#.. ..##..#...++##.. ...##....++##... ....##..++##.... .....##+##...... .......#........",
    "mcp-pm": "................ #######......... #+++++#...#####. #++##+#..#+++++# #++##+#..##+++## #+++++#..#.###.# "
              "#######..#.....# ...#.....##...## ...#.....#.###.# ...#.....#.....# ...#..#..##...## ...#####.#.###.# "
              "......#..#.....# ..........#####. ................ ................",
    # links, 9 x 9
    "site": "..#####.. .#..#..#. #...#...# #..#.#..# ######### #..#.#..# #...#...# .#..#..#. ..#####..",
    "github": "......... ..##.##.. .##...##. ##.....## #.......# ##.....## .##...##. ..##.##.. .........",
    "linkedin": "##....... ##....... ......... ##.##.##. ##.###### ##.##..## ##.##..## ##.##..## ##.##..##",
    "email": "......... ######### ##.....## #.#...#.# #..#.#..# #...#...# #.......# ######### .........",
    "arrow": "#####.. ....#.. ...##.. ..#.#.. .#..#.. #...... .......",
}
BAYER = [[0]]
while len(BAYER) < 8:                                    # 2 x 2 recursion up to the 8 x 8 threshold matrix
    BAYER = [[4 * v for v in row] + [4 * v + 2 for v in row] for row in BAYER] + \
            [[4 * v + 3 for v in row] + [4 * v + 1 for v in row] for row in BAYER]


# ── primitives ───────────────────────────────────────────────────────────
def measure(s, size, weight=400, ls=0.0, mono=False):
    table = METRICS["mono" if mono else "sans"][str(min((300, 400, 500, 600, 700), key=lambda w: abs(w - weight)))]
    return sum(table.get(ch, 0.6) for ch in s) * size + ls * size * len(s)


def svg(w, h, title, body, mono=False, style=""):
    """Wrap a drawing. Only the fonts the drawing uses are embedded."""
    faces = css = ""
    if "<text" in body.replace('<text class="mo"', ""):
        faces += (f"@font-face{{font-family:Figtree;font-weight:300 700;"
                  f"src:url(data:font/woff2;base64,{FIGTREE}) format('woff2')}}")
    if mono or 'class="mo"' in body:
        faces += (f"@font-face{{font-family:'JetBrains Mono';font-weight:100 800;"
                  f"src:url(data:font/woff2;base64,{MONO}) format('woff2')}}")
    css = f"{faces}text{{font-family:{SANS};white-space:pre}}.mo{{font-family:{MONOS}}}{style}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h:g}" viewBox="0 0 {w:g} {h:g}" '
            f'role="img" fill="none"><title>{escape(title)}</title><style>{css}</style>{body}</svg>')


def t(x, y, s, size=12, fill="text", weight=400, anchor=None, ls=0.0, mono=False):
    """Text. fill is a palette key; ls is tracking in em. End-anchored text is nudged so tracking
    does not leave a gap after the last letter."""
    if anchor == "end" and ls:
        x += ls * size
    c = ' class="mo"' if mono else ""
    a = f' text-anchor="{anchor}"' if anchor else ""
    w = f' font-weight="{weight}"' if weight != 400 else ""
    sp = f' letter-spacing="{ls * size:.2f}"' if ls else ""
    return (f'<text{c} x="{x:g}" y="{y:g}" font-size="{size}"{w}{sp} fill="{C[fill]}"{a} '
            f'xml:space="preserve">{escape(s)}</text>')


def label(x, y, s, fill="sec", size=12, anchor=None):
    """Terminal-style micro-label."""
    return t(x, y, s.upper(), size, fill, 500, anchor, .06, mono=True)


def rect(x, y, w, h, fill=None, stroke=None, rx=0, extra=""):
    f = C.get(fill, fill) if fill else "none"
    s = f' stroke="{C.get(stroke, stroke)}"' if stroke else ""
    r = f' rx="{rx}"' if rx else ""
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}"{r} fill="{f}"{s}{extra}/>'


def hline(y, x1, x2, color="line"):
    return f'<line x1="{x1:g}" y1="{y + .5:g}" x2="{x2:g}" y2="{y + .5:g}" stroke="{C[color]}"/>'


def vline(x, y1, y2, color="line"):
    return f'<line x1="{x + .5:g}" y1="{y1:g}" x2="{x + .5:g}" y2="{y2:g}" stroke="{C[color]}"/>'


def pixels(cells, x0, y0, px, color):
    """Draw grid cells {(col, row)} as one crisp path, merging horizontal runs."""
    d = []
    for c, r in sorted(cells, key=lambda p: (p[1], p[0])):
        if d and d[-1][1] == r and d[-1][0] + d[-1][2] == c:
            d[-1][2] += 1
        else:
            d.append([c, r, 1])
    path = "".join(f"M{x0 + c * px:g} {y0 + r * px:g}h{n * px:g}v{px:g}h-{n * px:g}z" for c, r, n in d)
    return f'<path shape-rendering="crispEdges" fill="{C[color]}" d="{path}"/>' if d else ""


def dither(cols, rows, density):
    """Cells switched on by ordered dithering; density(col, row) runs from 0 to 1."""
    return {(c, r) for r in range(rows) for c in range(cols) if density(c, r) * 64 > BAYER[r % 8][c % 8] + .5}


def sprite(name, x, y, px, main="text", second="ter"):
    rows = SPRITES[name].split()
    cells = lambda ch: {(c, r) for r, row in enumerate(rows) for c, v in enumerate(row) if v == ch}
    return pixels(cells("+"), x, y, px, second) + pixels(cells("#"), x, y, px, main)


def wordmark(s, x, y, px):
    cells = {(i * 8 + c, r) for i, ch in enumerate(s) for r, row in enumerate(GLYPHS[ch].split())
             for c, v in enumerate(row) if v == "#"}
    return pixels(cells, x, y, px, "text")


def card(w, h, bottom=0, fill="bg", stroke="line", s=4):
    """The shared frame: 2px border whose corners step in pixels. `bottom` leaves space under stacked cards."""
    a, r, b = 1, w - 1, h - bottom - 1
    return (f'<path d="M{a + 2 * s} {a}H{r - 2 * s}v{s}h{s}v{s}h{s}V{b - 2 * s}h-{s}v{s}h-{s}v{s}H{a + 2 * s}v-{s}h-{s}v-{s}'
            f'h-{s}V{a + 2 * s}h{s}v-{s}h{s}z" fill="{C[fill]}" stroke="{C[stroke]}" stroke-width="2" '
            f'shape-rendering="crispEdges"/>')


# ── 01 hero ──────────────────────────────────────────────────────────────
def density_field(w, rows, px):
    """A probability density (three Gaussians) rendered as ordered dither; it dissolves upwards."""
    cols = int(w / px)
    bumps = ((.16, .10, .50), (.55, .13, .62), (.87, .085, 1.0))
    curve = [sum(a * math.exp(-((c / cols - m) / s) ** 2 / 2) for m, s, a in bumps) for c in range(cols)]
    level = lambda c, r: max(0, min(1, (curve[c] * rows * 1.02 - (rows - 1 - r)) / rows)) ** 1.15
    return dither(cols, rows, level)


def header(mobile=False):
    title = f"{NAME}. {' '.join(TAGLINE)} {DEGREE}."
    if mobile:
        H, px, rows = 296, MPX, 25
        field = density_field(M - 4, rows, px)
        b = [card(M, H), pixels(field, 2, H - 14 - rows * px, px, "strong"),
             label(MP, 37, NAME, size=13), label(M - MP, 37, EDU, "ter", 13, "end"),
             wordmark("YOOSUF_", MP, 66, 6.5),
             t(MP, 168, TAGLINE[0], 21, "text", 500), t(MP, 195, TAGLINE[1], 21, "text", 500)]
        return svg(M, H, title, "".join(b))
    H, rows = 324, 26
    field = density_field(W - 12, rows, PX)
    b = [card(W, H), pixels({p for p in field if 1 < p[0] < (W - 12) // PX - 2 or p[1] < rows - 2}, 6, H - 6 - rows * PX, PX, "strong"),
         label(PAD, 44, NAME, size=13), label(W - PAD, 44, EDU, size=13, anchor="end"),
         wordmark("YOOSUF_", PAD, 72, 12),
         t(PAD, 232, " ".join(TAGLINE), 21, "text", 500)]
    return svg(W, H, title, "".join(b))


# ── section strip: label, dissolving rule, position ──────────────────────
def section(n, name, mobile=False):
    """The rule dissolves left to right; the four blocks show which section this is."""
    w, h, px, size = (M, 44, MPX, 14) if mobile else (W, 44, PX, 13)
    name_c, num_c, rule_c, off_c = ("both",) * 4 if mobile else ("text", "ter", "strong", "line")
    base = 28
    b = [label(0, base, f"0{n}", num_c, size), label(size * 2.2, base, name, name_c, size)]
    x = math.ceil((size * 2.2 + measure(name, size, 500, .06, True) + 14) / px) * px
    end = w - 4 * px * 3
    cols = int((end - 14 - x) / px)
    b.append(pixels(dither(cols, 3, lambda c, r: .8 * (1 - c / cols)), x, base - 3 * px + (1 if mobile else 2), px, rule_c))
    for i in range(4):
        cells = {(c, r) for c in range(2) for r in range(3)} if i < n else {(c, 2) for c in range(2)}
        b.append(pixels(cells, end + i * 3 * px + px, base - 3 * px + (1 if mobile else 2), px, name_c if i < n else off_c))
    return svg(w, h, f"0{n} {name}", "".join(b))


# ── 02 interests ─────────────────────────────────────────────────────────
def interests(mobile=False):
    title = "Interests: " + ", ".join(n for n, _ in INTERESTS) + "."
    w, cols, rh, pad, size = (M, 2, 62, MP, 15.5) if mobile else (W, 3, 56, PAD, 16)
    H = rh * (len(INTERESTS) // cols) + (16 if mobile else 20)
    b = [card(w, H)]
    for i, (name, art) in enumerate(INTERESTS):
        x, y = pad + (i % cols) * (w - pad) / cols, (H - rh * (len(INTERESTS) // cols)) / 2 + (i // cols) * rh
        b.append(sprite(art, round(x), round(y + rh / 2 - 12), 2))
        b.append(t(round(x) + 38, y + rh / 2 + 5.5, name, size, "text", 500))
    return svg(w, H, title, "".join(b))


# ── 03 projects ──────────────────────────────────────────────────────────
def project_title(p):
    return f"{p[2]}. {p[4]} Built with {', '.join(p[5])}." + (f" {p[6]}." if p[6] else "")


def showcase_title():
    return "Selected projects, shown one at a time. " + " ".join(project_title(p) for p in PROJECTS)


def techs(x, y, names, size):
    """Mono labels separated by single pixels."""
    b = []
    for i, n in enumerate(names):
        if i:
            b.append(rect(x, y - 6, 3, 3, "ter", extra=' shape-rendering="crispEdges"'))
            x += 12
        b.append(t(x, y, n, size, "sec", mono=True))
        x += measure(n, size, mono=True) + 9
    return "".join(b)


def wrap(s, width, size, weight=400):
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if measure(trial, size, weight) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + [cur] if cur else lines


def frame(w, h, left=True, right=True, top=True, bottom=True, s=4):
    """Part of the showcase border: the stage is open at the bottom, the link tabs close it."""
    a, r, b = 1, w - 1, h
    if not top and not bottom:                           # a middle row only has its outer sides
        return rect(0, 0, w, h, "bg") + "".join(rect(x, 0, 2, h, "line", extra=' shape-rendering="crispEdges"')
                                                for x, on in ((0, left), (w - 2, right)) if on)
    if top:
        d = f"M{a} {b}V{a + 2 * s}h{s}v-{s}h{s}v-{s}H{r - 2 * s}v{s}h{s}v{s}h{s}V{b}"
    else:
        b -= 1
        d = (f"M{a} 0V{b - 2 * s}h{s}v{s}h{s}v{s}" if left else f"M0 {b}") + \
            (f"H{r - 2 * s}v-{s}h{s}v-{s}h{s}V0" if right else f"H{w}")
    fill = d + "z" if top else (d if left else f"M0 0V{b}") + (d[d.index("H"):] if right and not left else "" if left else f"H{w}") + \
        ("" if right else "V0") + "z"
    return (f'<path d="{fill}" fill="{C["bg"]}"/>'
            f'<path d="{d}" stroke="{C["line"]}" stroke-width="2" shape-rendering="crispEdges"/>')


def counter(w, pad, lit, text, credit=""):
    """Top bar: position as text and as blocks, with any credit in between."""
    b = [label(pad, 31, text, "sec", 13)]
    if credit:
        x = pad + measure(text, 13, 500, .06, True) + 14
        b += [rect(x, 25, 3, 3, "ter", extra=' shape-rendering="crispEdges"'), label(x + 15, 31, credit, "ter", 13)]
    for i in range(len(PROJECTS)):
        b.append(pixels({(c, r) for c in range(2) for r in range(3)}, w - pad - (len(PROJECTS) - i) * 12 + 4, 20, 4,
                        "text" if i in lit else "line"))
    return "".join(b)


def pixel_front(x0, y0, cols, rows, px):
    """The transition. Every cell flashes as a grey pixel, blanks, flashes again and clears, in an order that
    sweeps left to right, loosened by fixed random offsets. Cells that fire together share one path."""
    steps, groups, rng = 18, {}, random.Random(8)        # seeded, so every build is identical
    for c in range(cols):
        for r in range(rows):
            k = int((.55 * c / cols + .45 * rng.random()) * steps)
            groups.setdefault(k, set()).add((c, r))
    return f'<g class="px" style="--p:{C["strong"]};--b:{C["bg"]}">' + "".join(
        pixels(cells, x0, y0, px, "bg").replace("<path", f'<path style="animation-delay:{k / steps * SWEEP:.3f}s"')
        for k, cells in sorted(groups.items())) + "</g>"


def showcase_css():
    """Each cell: pixel for 80 ms, blank while the projects swap underneath, pixel for 80 ms, clear."""
    flash, blank, n = .08, SWEEP + .2, len(PROJECTS)
    start = HOLD - SWEEP - blank - flash
    pct = lambda sec: f"{sec / HOLD * 100:.3f}%"
    swap = HOLD - start - (SWEEP + flash + blank) / 2    # time left in the cycle when the projects change
    return (f"@keyframes px{{0%{{fill:transparent}}{pct(start)}{{fill:var(--p)}}{pct(start + flash)}{{fill:var(--b)}}"
            f"{pct(start + blank)}{{fill:var(--p)}}{pct(start + blank + flash)},to{{fill:transparent}}}}"
            f"@keyframes show{{0%{{visibility:visible}}{100 / n:g}%,to{{visibility:hidden}}}}"
            f".px path{{fill:transparent;animation:px {HOLD}s step-end infinite}}"
            f".s{{visibility:hidden;animation:show {HOLD * n:g}s step-end infinite}}.s0{{visibility:visible}}"
            + "".join(f".s{i}{{animation-delay:{i * HOLD - swap - HOLD * n:.3f}s}}" for i in range(n))
            + ".still{display:none}@media(prefers-reduced-motion:reduce){.move{display:none}.still{display:inline}}")


def showcase(mobile=False):
    """One box, one project at a time. Nothing in it is clickable: GitHub shows it as an image, so the
    working controls are the link tabs below it."""
    n = len(PROJECTS)
    w, h, pad = (M, 348, MP) if mobile else (W, 256, PAD)
    scenes, still = [], [counter(w, pad, range(n), f"01 - 0{n}")]
    for i, (slug, _, name, short, desc, tags, credit) in enumerate(PROJECTS):
        b = [counter(w, pad, {i}, f"0{i + 1} / 0{n}", credit)]
        if mobile:
            size = min(26, int((w - 2 * pad) / measure(name, 1, 600, -.01)))
            b += [sprite(slug, pad, 70, 6), t(pad, 212, name, size, "text", 600, ls=-.01)]
            b += [t(pad, 242 + k * 23, ln, 16.5, "sec") for k, ln in enumerate(wrap(desc, w - 2 * pad, 16.5))]
            b.append(techs(pad, 312, tags, 12.5))
        else:
            cols, rows = 60, 34
            fade = dither(cols, rows, lambda c, r: max(0, 1 - math.hypot((cols - c) / cols, (rows - r) / rows * 1.75)) ** 1.1 * .85)
            b += [pixels(fade, w - 9 - cols * PX, h - 4 - rows * PX, PX, "line"), sprite(slug, pad, 80, 8),
                  t(196, 122, name, 32, "text", 600, ls=-.015), t(196, 156, desc, 17, "sec"), techs(196, 190, tags, 13)]
        per, sp, rh = (2, 2, 72) if mobile else (4, 3, 94)
        x, y = pad + (i % per) * (w - 2 * pad) / per, 54 + (i // per) * rh + rh / 2
        still += [sprite(slug, round(x), round(y - 8 * sp), sp), t(x + 16 * sp + 14, y - 3, short, 15.5, "text", 600),
                  t(x + 16 * sp + 14, y + 17, tags[0], 12, "sec", mono=True)]
        scenes.append(f'<g class="s s{i}">{"".join(b)}</g>')
    px = 10 if mobile else 12
    cols, rows = (w - 12) // px, (h - 52) // px
    front = pixel_front((w - cols * px) / 2, 50, cols, rows, px)
    rule = hline(47, 2, w - 2)
    body = (frame(w, h) + rule + f'<g class="move">{"".join(scenes)}{front}</g><g class="still">{"".join(still)}</g>')
    return svg(w, h, showcase_title(), body, style=showcase_css())


def tab_place(i):
    """(row, column, tabs in that row) of link tab i."""
    for row, size in enumerate(TAB_ROWS):
        if i < size:
            return row, i, size
        i -= size


def tab(i, mobile=False):
    """A real link, one per repository, drawn as a piece of the showcase's bottom edge."""
    slug, _, name, short, *_ = PROJECTS[i]
    row, col, per = tab_place(i)
    left, right, bottom = col == 0, col == per - 1, row == len(TAB_ROWS) - 1
    w, h = (M / per, 58) if mobile else (W / per, 50)
    b = [frame(w, h, left, right, top=False, bottom=bottom), hline(0, 2 * left, w - 2 * right)]
    if not left:
        b.append(vline(0, 0, h - 2 * bottom))
    if mobile:
        x = round(w / 2 - 38)
        b += [sprite(slug, x, 13, 2), t(x + 40, 34, f"0{i + 1}", 14, "sec", 500, mono=True),
              sprite("arrow", x + 64, 24, 1.5, "sec")]
    else:
        x = PAD if left else 20
        b += [t(x, 30, f"0{i + 1}", 13, "ter", 500, mono=True), t(x + 26, 30, short, 14.5, "text", 500),
              sprite("arrow", w - (PAD if right else 20) - 11, 20, 1.5, "sec")]
    return svg(w, h, f"{name} on GitHub", "".join(b))


# ── 04 connect ───────────────────────────────────────────────────────────
def chip(slug, text, title):
    h, size = 44, 14
    w = round(46 + measure(text, size, 500) + 18)
    return svg(w, h, title, card(w, h, stroke="strong") + sprite(slug, 17, 13, 2) + t(46, 27, text, size, "text", 500))


# ── build ────────────────────────────────────────────────────────────────
def use_theme(name):
    C.clear()
    C.update(THEMES[name])


def adaptive(draw):
    """Draw a phone card in both palettes and let the device theme pick one (dark when unknown)."""
    use_theme("dark")
    dark = draw()
    use_theme("light")
    light = draw()
    cut = dark.index("</style>")
    start = cut + len("</style>")
    rule = ".l{display:none}@media(prefers-color-scheme:light){.d{display:none}.l{display:inline}}"
    return (dark[:cut] + rule + "</style>" + f'<g class="d">{dark[start:-6]}</g><g class="l">{light[start:-6]}</g></svg>')


def write(folder, name, content):
    (OUT / folder).mkdir(parents=True, exist_ok=True)
    (OUT / folder / name).write_text(content)


SECTIONS = [(2, "Interests"), (3, "Selected projects"), (4, "Connect")]


def picture(name, alt, href=None, phone=True):
    """One README image: phone source first, then light, then dark as the fallback."""
    size = ' width="100%"' if phone else ""
    rows = [f'  <source media="(max-width: 600px)" srcset="assets/mobile/{name}.svg">'] if phone else []
    rows += [f'  <source media="(prefers-color-scheme: light)" srcset="assets/light/{name}.svg">',
             f'  <img src="assets/dark/{name}.svg"{size} alt={quoteattr(alt)}>']
    a, z = (f'<a href="{href}">', "</a>") if href else ("", "")
    return "\n".join([f"{a}<picture>", *rows, f"</picture>{z}"])


def tabs():
    """The link tabs. Any space between them would show as a gap, so line breaks go inside the <a> tags."""
    return "".join(
        f'<a\n href="https://github.com/YOOSUF-HUB/{p[1]}"><picture>'
        f'<source media="(max-width: 600px)" srcset="assets/mobile/tab-{p[0]}.svg">'
        f'<source media="(prefers-color-scheme: light)" srcset="assets/light/tab-{p[0]}.svg">'
        f'<img src="assets/dark/tab-{p[0]}.svg" width="{100 / tab_place(i)[2]:.5g}%" align="top" alt={quoteattr(p[2] + " on GitHub")}>'
        f"</picture></a>" for i, p in enumerate(PROJECTS))


def readme():
    """One <p> block without blank lines: GitHub's parser ends a paragraph at any line starting with <source>."""
    strip = {n: picture(f"section-0{n}", name) for n, name in SECTIONS}
    return "\n".join([
        "<!-- Generated. Edit the content in tools/build_assets.py, then run: python3 tools/build_assets.py --readme -->",
        "<p>" + picture("header", f"{NAME}. {' '.join(TAGLINE)} {DEGREE}.", LINKS[0][2]),
        strip[2],
        picture("interests", "Interests: " + ", ".join(n for n, _ in INTERESTS)),
        strip[3],
        picture("showcase", showcase_title(), LINKS[1][2] + "?tab=repositories").replace('width="100%"', 'width="100%" align="top"'),
        tabs(),
        strip[4],
        *(picture(f"chip-{slug}", alt, href, phone=False) for slug, _, href, alt in LINKS),
    ]) + "</p>\n"


def main():
    cards = {"header.svg": header, "interests.svg": interests, "showcase.svg": showcase}
    for n, name in SECTIONS:
        cards[f"section-0{n}.svg"] = lambda mobile=False, a=n, b=name: section(a, b, mobile)
    for i, p in enumerate(PROJECTS):
        cards[f"tab-{p[0]}.svg"] = lambda mobile=False, a=i: tab(a, mobile)
    chips = {f"chip-{slug}.svg": (slug, text, alt) for slug, text, _, alt in LINKS}
    for theme in THEMES:
        use_theme(theme)
        for name, draw in cards.items():
            write(theme, name, draw())
        for name, args in chips.items():
            write(theme, name, chip(*args))
    for name, draw in cards.items():
        write("mobile", name, adaptive(lambda: draw(True)))
    keep = {*cards, *chips, "stats.svg"}                 # stats.svg is optional, from build_stats.py
    for old in OUT.glob("*/*.svg"):
        if old.name not in keep:
            old.unlink()
    if "--readme" in sys.argv:
        (ROOT.parent / "README.md").write_text(readme())
    print(f"wrote {len(cards) + len(chips)} cards x 2 themes, {len(cards)} phone cards")


if __name__ == "__main__":
    main()
