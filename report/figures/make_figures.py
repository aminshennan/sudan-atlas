"""Draw the report's figures as SVG files in report/figures/, in the Sudan Atlas website's theme.

Charts read their numbers from the pipeline's output (data/tests/comparison_results.json, written by
`python -m pipeline compare`). The site's fonts (Inter, Inter Tight, JetBrains Mono; SIL OFL, in
report/fonts/) are embedded in each SVG, so a figure looks the same wherever it is opened.
Run from the repository root: .venv/bin/python report/figures/make_figures.py
"""

import base64
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
FONTS = ROOT / "report" / "fonts"

# The website's tokens (sudan-atlas-site, src/styles/base.css).
WHITE, GRAPHITE, GRAPHITE_3 = "#ffffff", "#18181b", "#3f3f46"
SIGNAL, MIST, SURFACE, MUTED = "#0e7c66", "#e4e4e7", "#f4f4f5", "#52525b"
WARN, NODATA, LIGHT = "#8a3a06", "#d4d4d8", "#a1a1aa"
# Data marks: a step of the signal green with enough chroma for a chart mark, and a warm mark for
# "wrong". The pair passes the colour-vision checks (dataviz validate_palette.js).
RIGHT_MARK, WRONG_MARK = "#00826a", "#c2570c"

BODY = "Inter, system-ui, sans-serif"
DISPLAY = "Inter Tight, Inter, system-ui, sans-serif"
MONO = "JetBrains Mono, ui-monospace, monospace"

COMPARISON = json.loads((ROOT / "data/tests/comparison_results.json").read_text())


def _font_css() -> str:
    faces = [("Inter", "inter-latin-wght-normal.woff2"), ("Inter Tight", "inter-tight-latin-wght-normal.woff2"),
             ("JetBrains Mono", "jetbrains-mono-latin-wght-normal.woff2")]
    out = []
    for family, file in faces:
        data = base64.b64encode((FONTS / file).read_bytes()).decode()
        out.append(f"@font-face{{font-family:'{family}';font-weight:100 900;"
                   f"src:url(data:font/woff2;base64,{data}) format('woff2');}}")
    return "".join(out)


FONT_CSS = _font_css()


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return max(0.0, c - h), min(1.0, c + h)


def result(test_set: str, method_prefix: str, hint: bool = True) -> dict:
    for r in COMPARISON["results"]:
        if r["test_set"] == test_set and r["state_hint"] == hint and r["method"].startswith(method_prefix):
            return r
    raise KeyError(method_prefix)


def t(x, y, s, size=12, fill=GRAPHITE, anchor="start", weight=400, family=BODY, spacing=None, upper=False):
    s = s.upper() if upper else s
    ls = f' letter-spacing="{spacing}"' if spacing is not None else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}"{ls}>{escape(s)}</text>')


def eyebrow(x, y, s, fill=SIGNAL, anchor="start", size=10):
    """The site's eyebrow: JetBrains Mono, upper case, letter-spaced."""
    return t(x, y, s, size, fill, anchor, 500, MONO, "0.08em", upper=True)


def mono(x, y, s, size=11, fill=MUTED, anchor="start", weight=400):
    return t(x, y, s, size, fill, anchor, weight, MONO)


def rect(x, y, w, h, fill=WHITE, stroke=MIST, rx=12, sw=1):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>')


def chip(x, y, s, size=11, fill=SURFACE, color=GRAPHITE, anchor="start"):
    """A code chip like the site's `npm install` pills: surface background, mono text."""
    w = 0.6 * size * len(s) + 16
    x0 = x - w if anchor == "end" else x
    return rect(x0, y, w, size + 12, fill, fill, 6) + mono(x0 + 8, y + size + 3, s, size, color)


def svg(name, width, height, body, title, desc) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'role="img" aria-labelledby="{name}-t {name}-d">\n<title id="{name}-t">{escape(title)}</title>\n'
            f'<desc id="{name}-d">{escape(desc)}</desc>\n<style>{FONT_CSS}</style>\n'
            f'<rect width="{width}" height="{height}" fill="{WHITE}"/>\n' + "\n".join(body) + "\n</svg>\n")


SHORT = {
    "Exact official name": "Exact official name",
    "Normalised official name": "Normalised official name",
    "Normalised name or reviewed variant": "Normalised name or variant",
    "General-purpose fuzzy matching (WRatio, cut-off 90)": "Fuzzy matching, cut-off 90",
    "General-purpose fuzzy matching (WRatio, looser cut-off 70)": "Fuzzy matching, cut-off 70",
    "Sudan Atlas without variant spellings": "Sudan Atlas without variants",
    "Sudan Atlas (as released)": "Sudan Atlas",
}
ORDER = list(SHORT)


# A. How a name is matched -------------------------------------------------------------------------

def fig_a():
    W, H = 680, 548
    b = []
    # The input, as on the site's "matching in your browser" card.
    b.append(rect(0.5, 0.5, W - 1, 66, WHITE, MIST))
    b.append(eyebrow(20, 24, "Input", MUTED))
    b.append(t(20, 50, "El Hasaheesa", 22, GRAPHITE, weight=600, family=DISPLAY, spacing="-0.02em"))
    b.append(chip(W - 20, 22, 'state_hint="Al Gezira", level=2', anchor="end"))

    steps = [
        ("01", "Normalise", "Unify Arabic letters and Latin spellings;", "drop articles and words such as “locality”.", "hasahesa"),
        ("02", "Narrow", "Keep only places of the given level", "and inside the given state.", "8 localities of Aj Jazirah"),
        ("03", "Look up", "Official names score 1.00; the 1,180", "reviewed variant spellings score 0.98.", "not found"),
        ("04", "Score", "Best of five similarities: spelling, word order,", "spacing, consonants, and partial names.", "Al Hasahisa 0.90 · next 0.56"),
        ("05", "Decide", "Return a code only if the best score is ≥ 0.82", "and leads the next by ≥ 0.05.", "0.90 ≥ 0.82 · lead 0.34"),
    ]
    rail_x, top, gap = 34, 108, 64
    last = top + gap * (len(steps) - 1)
    b.append(f'<line x1="{rail_x}" x2="{rail_x}" y1="{top - 30}" y2="{last + 64}" stroke="{MIST}" stroke-width="2"/>')
    for i, (num, name, line1, line2, example) in enumerate(steps):
        y = top + i * gap
        b.append(f'<circle cx="{rail_x}" cy="{y - 4}" r="11" fill="{WHITE}" stroke="{SIGNAL}" stroke-width="1.5"/>')
        b.append(mono(rail_x, y - 0.5, num, 9.5, SIGNAL, "middle", 600))
        b.append(eyebrow(64, y, name))
        b.append(t(64, y + 18, line1, 12.5, GRAPHITE))
        b.append(t(64, y + 34, line2, 12.5, GRAPHITE))
        b.append(chip(W - 20, y - 14, example, 11, SURFACE, GRAPHITE_3, "end"))
    b.append(mono(W - 20, top + 2 * gap + 26, "if found: skip to 05", 10, MUTED, "end"))

    # Outcomes, as the site shows a match and an ambiguous name.
    oy = last + 64
    b.append(f'<circle cx="{rail_x}" cy="{oy + 28}" r="4" fill="{SIGNAL}"/>')
    b.append(f'<line x1="{rail_x}" x2="64" y1="{oy + 28}" y2="{oy + 28}" stroke="{MIST}" stroke-width="2"/>')
    cw = (W - 64 - 16 - 1) / 2
    b.append(rect(64, oy, cw, 92, WHITE, MIST))
    b.append(eyebrow(84, oy + 24, "Yes: a P-code"))
    b.append(t(84, oy + 52, "Al Hasahisa", 20, GRAPHITE, weight=600, family=DISPLAY, spacing="-0.02em"))
    b.append(mono(84, oy + 74, "SD15034 · fuzzy · score 0.90", 11))
    x2 = 64 + cw + 16
    b.append(rect(x2, oy, cw, 92, WHITE, MIST))
    b.append(eyebrow(x2 + 20, oy + 24, "No: it asks", WARN))
    b.append(t(x2 + 20, oy + 52, "Gallabat", 20, GRAPHITE, weight=600, family=DISPLAY, spacing="-0.02em"))
    b.append(t(x2 + cw - 20, oy + 52, "2 places: you choose", 13, WARN, "end", 600))
    b.append(mono(x2 + 20, oy + 74, "SD12077 / SD12083 · 0.98 each", 11))
    return svg("a", W, H, b, "How a name is matched",
               "Five steps, with the example El Hasaheesa in Al Gezira: normalise to hasahesa; narrow to the 8 localities "
               "of Aj Jazirah; look up official names and variants (not found); score every candidate (Al Hasahisa 0.90, "
               "next 0.56); decide (0.90 is at least 0.82 and leads by 0.34), returning SD15034. A name such as Gallabat, "
               "which fits two places equally, gets no code and the user chooses.")


# B. Finding versus being wrong ----------------------------------------------------------------------

def fig_b():
    W, H = 680, 440
    L, R, T, B = 60, 660, 34, 380
    xmax = 12
    sx = lambda v: L + (R - L) * v / xmax
    sy = lambda v: B - (B - T) * v / 100
    b = []
    for v in range(0, 101, 25):
        b.append(f'<line x1="{L}" x2="{R}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{MIST}"/>')
        b.append(mono(L - 10, sy(v) + 4, f"{v}%", 10, MUTED, "end"))
    for v in range(0, xmax + 1, 2):
        b.append(mono(sx(v), B + 18, f"{v}%", 10, MUTED, "middle"))
    b.append(f'<line x1="{L}" x2="{R}" y1="{B}" y2="{B}" stroke="{LIGHT}"/>')
    b.append(t(R, B + 40, "Wrong codes, share of all 148 names →", 11.5, MUTED, "end"))
    b.append(t(L - 50, 14, "↑ Right place first time, share of the 92 names that should match", 11.5, MUTED))

    pts = {}
    for m in ORDER:
        r = result("independent", m)
        pts[m] = (100 * r["wrong"] / r["names"], 100 * r["right"] / r["should_match"], r)
    for m, (x, y, r) in pts.items():
        atlas = m == "Sudan Atlas (as released)"
        lo, hi = (100 * v for v in wilson(r["right"], r["should_match"]))
        b.append(f'<line x1="{sx(x):.1f}" x2="{sx(x):.1f}" y1="{sy(lo):.1f}" y2="{sy(hi):.1f}" '
                 f'stroke="{RIGHT_MARK if atlas else LIGHT}" stroke-width="3" stroke-linecap="round" opacity="0.35"/>')
    labels = {  # (dx, dy, anchor) for the name; the values go on the line below it
        "Normalised name or reviewed variant": (12, 4, "start"),
        "General-purpose fuzzy matching (WRatio, cut-off 90)": (12, 4, "start"),
        "General-purpose fuzzy matching (WRatio, looser cut-off 70)": (-12, 22, "end"),
        "Sudan Atlas without variant spellings": (-12, 4, "end"),
        "Sudan Atlas (as released)": (-14, 4, "end"),
    }
    for m, (x, y, r) in pts.items():
        atlas = m == "Sudan Atlas (as released)"
        b.append(f'<circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="{7 if atlas else 5}" '
                 f'fill="{RIGHT_MARK if atlas else GRAPHITE_3}" stroke="{WHITE}" stroke-width="2"/>')
        if m not in labels:
            continue
        dx, dy, anchor = labels[m]
        b.append(t(sx(x) + dx, sy(y) + dy, SHORT[m], 12.5 if atlas else 11.5, GRAPHITE if atlas else GRAPHITE_3, anchor,
                   600 if atlas else 400))
        b.append(mono(sx(x) + dx, sy(y) + dy + 15, f"{y:.0f}% right · {x:.1f}% wrong", 10,
                      SIGNAL if atlas else MUTED, anchor))
    # The two lookups sit almost on top of each other: label them together.
    (x1, y1, _), (x2, y2, _) = pts["Exact official name"], pts["Normalised official name"]
    b.append(t(sx(x2) + 12, sy((y1 + y2) / 2) + 8, "Exact or normalised official name", 11.5, GRAPHITE_3))
    b.append(mono(sx(x2) + 12, sy((y1 + y2) / 2) + 23, f"{y1:.0f}–{y2:.0f}% right · 0–{x2:.1f}% wrong", 10, MUTED))

    # The message: answering about as often, Sudan Atlas is right more often and wrong less often.
    fx, fy, fr = pts["General-purpose fuzzy matching (WRatio, looser cut-off 70)"]
    ax, ay, ar = pts["Sudan Atlas (as released)"]
    b.append(f'<path d="M{sx(fx):.1f},{sy(fy) - 8:.1f} L{sx(ax) + 6:.1f},{sy(ay) + 8:.1f}" stroke="{SIGNAL}" '
             f'stroke-width="1.2" stroke-dasharray="3 3" fill="none"/>')
    mx, my = R, sy(52)
    for k, line in enumerate([f"Answering about as often ({fr['answered']} vs {ar['answered']} names),",
                              f"Sudan Atlas gets {ar['right'] - fr['right']} more right",
                              f"and {fr['wrong'] - ar['wrong']} fewer wrong than fuzzy matching at 70."]):
        b.append(t(mx, my + 16 * k, line, 11.5, SIGNAL, "end", 600))
    b.append(t(0, H - 4, "Independent test, state given. Vertical bars: 95 % intervals for right first time.", 10, LIGHT))
    return svg("b", W, H, b, "Finding the right place against giving wrong codes",
               "Each method on the independent test, by right first time and wrong codes. Lookups find 30 to 49 % with "
               "0 to 2 % wrong. Sudan Atlas finds 90 % with 6.8 % wrong; loose fuzzy matching, answering about as often, "
               "finds 75 % with 9.5 % wrong.")


# C. What each part adds ---------------------------------------------------------------------------

def fig_c():
    W, H = 680, 360
    L, R, T, B = 52, 560, 24, 290
    steps = [("Exact official name", "Exact", "official name"),
             ("Normalised official name", "+ spelling", "rules"),
             ("Sudan Atlas without variant spellings", "+ combined", "similarity"),
             ("Sudan Atlas (as released)", "+ variant", "spellings")]
    sx = lambda i: L + 40 + (R - L - 80) * i / (len(steps) - 1)
    sy = lambda v: B - (B - T) * v / 100
    b = []
    for v in range(0, 101, 25):
        b.append(f'<line x1="{L}" x2="{R}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{MIST}"/>')
        b.append(mono(L - 10, sy(v) + 4, f"{v}%", 10, MUTED, "end"))
    b.append(f'<line x1="{L}" x2="{R}" y1="{B}" y2="{B}" stroke="{LIGHT}"/>')
    for i, (_, a, c) in enumerate(steps):
        b.append(eyebrow(sx(i), B + 22, f"0{i + 1}", MUTED, "middle"))
        b.append(t(sx(i), B + 40, a, 12, GRAPHITE, "middle", 600))
        b.append(t(sx(i), B + 55, c, 12, GRAPHITE, "middle", 600))
    series = [("first", LIGHT, MUTED, "First test set"), ("independent", RIGHT_MARK, SIGNAL, "Independent test")]
    for test_set, color, ink, name in series:
        vals = [100 * result(test_set, m)["right"] / result(test_set, m)["should_match"] for m, *_ in steps]
        pts = " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(vals))
        b.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/>')
        for i, v in enumerate(vals):
            b.append(f'<circle cx="{sx(i):.1f}" cy="{sy(v):.1f}" r="5" fill="{color}" stroke="{WHITE}" stroke-width="2"/>')
            last = i == len(vals) - 1
            above = (test_set == "independent") != last
            if last:
                b.append(mono(sx(i), sy(v) + (20 if test_set == "independent" else -12), f"{v:.1f}%", 10.5, ink, "middle",
                              600 if test_set == "independent" else 400))
                continue
            nudge = (34, 14) if (test_set == "first" and i == 2) else (0, -12 if above else 20)
            b.append(mono(sx(i) + nudge[0], sy(v) + nudge[1], f"{v:.1f}%", 10.5, ink, "middle",
                          600 if test_set == "independent" else 400))
        b.append(t(sx(3) + 26, sy(vals[-1]) + (8 if test_set == "independent" else 0), name, 12, ink, weight=600))
    return svg("c", W, H, b, "What each part of the matcher adds",
               "Right first time as each part is added, on both test sets: exact official names (30.4 % independent, 7.1 % "
               "first set), spelling rules (31.5 %, 17.8 %), combined similarity (78.3 %, 77.9 %) and variant spellings "
               "(90.2 %, 94.9 %).")


# D. What happens to every name ---------------------------------------------------------------------

def fig_d():
    W, H = 680, 372
    label_w, T, row, bar_h = 170, 76, 36, 20
    p1x, p1w = label_w + 14, 270
    p2x, p2w = p1x + p1w + 26, 160
    b = []
    legend = [(RIGHT_MARK, "Right"), (NODATA, "No code: the user chooses"), (WRONG_MARK, "Wrong code")]
    lx = p1x
    for color, name in legend:
        b.append(rect(lx, 6, 12, 12, color, color, 3))
        b.append(t(lx + 18, 16.5, name, 11.5, GRAPHITE))
        lx += 34 + len(name) * 6.4
    b.append(eyebrow(p1x, T - 16, "92 names that should match", MUTED))
    b.append(eyebrow(p2x, T - 16, "56 that should match nothing", MUTED))
    for i, m in enumerate(ORDER):
        r = result("independent", m)
        y = T + i * row
        atlas = m == "Sudan Atlas (as released)"
        b.append(t(label_w, y + bar_h / 2 + 4.5, SHORT[m], 12, GRAPHITE, "end", 600 if atlas else 400))
        segs1 = [(r["right"], RIGHT_MARK), (r["no_answer"], NODATA), (r["wrong_place"], WRONG_MARK)]
        non = r["names"] - r["should_match"]
        segs2 = [(non - r["matched_non_place"], RIGHT_MARK), (r["matched_non_place"], WRONG_MARK)]
        for segs, x0, w, n in ((segs1, p1x, p1w, r["should_match"]), (segs2, p2x, p2w, non)):
            x = x0
            for k, color in segs:
                if k == 0:
                    continue
                sw = w * k / n
                b.append(rect(x, y, max(sw - 2, 1.5), bar_h, color, color, 3))
                if sw > 20:
                    b.append(mono(x + (sw - 2) / 2, y + bar_h / 2 + 4, str(k), 10,
                                  GRAPHITE if color == NODATA else WHITE, "middle", 600))
                x += sw
    b.append(t(0, H - 22, "Independent test, state given; counts of names. For a name that should match nothing, the right", 10, LIGHT))
    b.append(t(0, H - 8, "answer is no code. A wrong code is a wrong place, or any code for a name that should match nothing.", 10, LIGHT))
    return svg("d", W, H, b, "What each method does with every name",
               "For each method on the independent test: of the 92 names that should match, how many it gets right, "
               "leaves without a code or sends to a wrong place; of the 56 that should match nothing, how many it "
               "correctly leaves without a code and how many it wrongly gives one.")


FIGURES = {"a_flow": fig_a, "b_tradeoff": fig_b, "c_parts": fig_c, "d_outcomes": fig_d}

if __name__ == "__main__":
    for name, f in FIGURES.items():
        (OUT / f"{name}.svg").write_text(f(), encoding="utf-8")
        print("wrote", OUT / f"{name}.svg")
