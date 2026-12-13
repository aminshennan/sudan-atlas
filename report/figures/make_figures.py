"""Draw the candidate figures for the technical report as SVG files in report/figures/.

Charts read their numbers from the pipeline's outputs (data/tests/comparison_results.json and
build/reports/match_evaluation.json, written by `python -m pipeline compare` and `evaluate`).
Run from the repository root: .venv/bin/python report/figures/make_figures.py
"""

import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

FONT = "DejaVu Sans, Noto Sans, Arial, sans-serif"
INK, MUTED, FAINT = "#1a1a1a", "#5a5a5a", "#8a8a8a"
GRID, AXIS = "#e8e8e8", "#b5b5b5"
BLUE, ORANGE = "#257de0", "#f47230"  # categorical slots 1 and 2 (validated as a pair)
BLUE_DARK, ORANGE_DARK = "#1757ac", "#b84a12"  # text-safe steps for labels beside the marks
GREY_MARK, NO_ANSWER = "#8f8f8f", "#d4d4d4"
ACCENT = "#1f5f4a"  # the report's heading colour, used for diagram outlines
BOX_FILL, BOX_LINE = "#f4f7f5", "#9bb5aa"

COMPARISON = json.loads((ROOT / "data/tests/comparison_results.json").read_text())
EVALUATION = json.loads((ROOT / "build/reports/match_evaluation.json").read_text())


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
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


def text(x, y, s, size=11, fill=INK, anchor="start", weight="normal", style="normal", baseline=None):
    b = f' dominant-baseline="{baseline}"' if baseline else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}" font-style="{style}"{b}>{escape(s)}</text>')


def svg(width, height, body, title, desc) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'font-family="{FONT}" role="img" aria-labelledby="t d">\n<title id="t">{escape(title)}</title>\n'
            f'<desc id="d">{escape(desc)}</desc>\n<rect width="{width}" height="{height}" fill="#ffffff"/>\n'
            + "\n".join(body) + "\n</svg>\n")


def arrow_defs() -> str:
    return ('<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,1 L9,5 L0,9 z" fill="{MUTED}"/></marker></defs>')


def box(x, y, w, h, lines, fill=BOX_FILL, stroke=BOX_LINE, size=11, bold_first=False, dash=False, rx=6):
    d = ' stroke-dasharray="4 3"' if dash else ""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"{d}/>']
    lh = size * 1.32
    y0 = y + h / 2 - lh * (len(lines) - 1) / 2
    for i, line in enumerate(lines):
        out.append(text(x + w / 2, y0 + i * lh, line, size=size, anchor="middle", baseline="middle",
                        weight="bold" if (bold_first and i == 0) else "normal"))
    return "\n".join(out)


def line(x1, y1, x2, y2, color=MUTED, width=1.3, arrow=True, dash=False):
    m = ' marker-end="url(#arr)"' if arrow else ""
    d = ' stroke-dasharray="4 3"' if dash else ""
    return f'<path d="M{x1},{y1} L{x2},{y2}" stroke="{color}" stroke-width="{width}" fill="none"{m}{d}/>'


def path(d, color=MUTED, width=1.3, arrow=True):
    m = ' marker-end="url(#arr)"' if arrow else ""
    return f'<path d="{d}" stroke="{color}" stroke-width="{width}" fill="none"{m}/>'


# A. How a name is matched -------------------------------------------------------------------------

def fig_a():
    W, H = 640, 560
    cx, bw = 250, 300
    x = cx - bw / 2
    b = [arrow_defs()]
    rows = [
        (20, 48, ["A name, with an optional state and level", "“El Hasaheesa”, state “Al Gezira”, level 2"], True),
        (96, 44, ["1  Normalise into keys", "“hasahesa”"], True),
        (168, 44, ["2  Keep candidates of that level and state", "the 8 localities of Aj Jazirah"], True),
        (240, 44, ["3  Look up the keys", "official names and 1,180 variant spellings"], True),
        (330, 44, ["4  Otherwise, score every candidate", "Al Hasahisa 0.90; next best 0.56"], True),
        (420, 52, ["5  Is the best score ≥ 0.82", "and ahead of the next by ≥ 0.05?"], True),
    ]
    for y, h, lines, bold in rows:
        b.append(box(x, y, bw, h, lines, bold_first=bold))
    for (y1, h1, *_), (y2, *_rest) in zip(rows, rows[1:]):
        b.append(line(cx, y1 + h1, cx, y2 - 2))
    # look-up hit goes straight to the decision
    b.append(path(f"M{x + bw},{262} L{x + bw + 40},{262} L{x + bw + 40},{446} L{x + bw + 2},{446}"))
    b.append(text(x + bw + 46, 300, "found:", 10, MUTED))
    b.append(text(x + bw + 46, 314, "official 1.0,", 10, MUTED))
    b.append(text(x + bw + 46, 328, "variant 0.98", 10, MUTED))
    b.append(text(cx + 8, 312, "not found", 10, MUTED))
    # outcomes
    b.append(line(cx - 60, 472, cx - 60, 498))
    b.append(text(cx - 66, 490, "yes", 10, MUTED, anchor="end"))
    b.append(box(x - 40, 500, 200, 44, ["Return the P-code", "SD15034  Al Hasahisa"], fill="#eaf2fc", stroke=BLUE, bold_first=True))
    b.append(line(cx + 60, 472, cx + 60, 498))
    b.append(text(cx + 66, 490, "no", 10, MUTED))
    b.append(box(cx + 30, 500, 250, 44, ["Return no code: “ambiguous” or “none”", "with the 3 best candidates to choose from"],
                 fill="#fdf0e9", stroke=ORANGE, bold_first=True, size=10.5))
    return svg(W, H, b, "How a name is matched",
               "Flowchart: normalise, limit candidates, look up official names and variants, otherwise score with the "
               "combined similarity, then return a code only if the best score is at least 0.82 and leads by 0.05.")


# B. Finding versus being wrong ----------------------------------------------------------------------

SHORT = {
    "Exact official name": "Exact official name",
    "Normalised official name": "Normalised name",
    "Normalised name or reviewed variant": "Normalised name or variant",
    "General-purpose fuzzy matching (WRatio, cut-off 90)": "Fuzzy matching, cut-off 90",
    "General-purpose fuzzy matching (WRatio, looser cut-off 70)": "Fuzzy matching, cut-off 70",
    "Sudan Atlas without variant spellings": "Sudan Atlas without variants",
    "Sudan Atlas (as released)": "Sudan Atlas",
}
ORDER = list(SHORT)


def fig_b():
    W, H = 640, 430
    L, R, T, B = 64, 600, 30, 370
    xmax, ymax = 16, 100
    sx = lambda v: L + (R - L) * v / xmax
    sy = lambda v: B - (B - T) * v / ymax
    b = []
    for v in range(0, 101, 20):
        b.append(f'<line x1="{L}" x2="{R}" y1="{sy(v)}" y2="{sy(v)}" stroke="{GRID}"/>')
        b.append(text(L - 8, sy(v) + 4, f"{v} %", 10, MUTED, "end"))
    for v in range(0, 17, 4):
        b.append(f'<line x1="{sx(v)}" x2="{sx(v)}" y1="{T}" y2="{B}" stroke="{GRID}"/>')
        b.append(text(sx(v), B + 18, f"{v} %", 10, MUTED, "middle"))
    b.append(f'<line x1="{L}" x2="{R}" y1="{B}" y2="{B}" stroke="{AXIS}"/>')
    b.append(text((L + R) / 2, B + 40, "Wrong codes, share of all 148 names", 11, MUTED, "middle"))
    b.append(f'<text transform="translate(18,{(T + B) / 2}) rotate(-90)" font-size="11" fill="{MUTED}" text-anchor="middle">'
             "Right place first time (of 92 names)</text>")
    offsets = {  # label placement, chosen by eye to avoid collisions
        "Exact official name": (10, 16, "start"),
        "Normalised official name": (12, -6, "start"),
        "Normalised name or reviewed variant": (12, -4, "start"),
        "General-purpose fuzzy matching (WRatio, cut-off 90)": (12, 4, "start"),
        "General-purpose fuzzy matching (WRatio, looser cut-off 70)": (-10, 20, "end"),
        "Sudan Atlas without variant spellings": (10, -10, "start"),
        "Sudan Atlas (as released)": (12, -10, "start"),
    }
    for m in ORDER:
        r = result("independent", m)
        x, y = 100 * r["wrong"] / r["names"], 100 * r["right"] / r["should_match"]
        xl, xh = (100 * v for v in wilson(r["wrong"], r["names"]))
        yl, yh = (100 * v for v in wilson(r["right"], r["should_match"]))
        atlas = m.startswith("Sudan Atlas (")
        color = BLUE if atlas else GREY_MARK
        b.append(f'<line x1="{sx(xl):.1f}" x2="{sx(xh):.1f}" y1="{sy(y):.1f}" y2="{sy(y):.1f}" stroke="{color}" stroke-width="1" opacity="0.55"/>')
        b.append(f'<line x1="{sx(x):.1f}" x2="{sx(x):.1f}" y1="{sy(yl):.1f}" y2="{sy(yh):.1f}" stroke="{color}" stroke-width="1" opacity="0.55"/>')
        b.append(f'<circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="{6 if atlas else 5}" fill="{color}" stroke="#fff" stroke-width="2"/>')
        dx, dy, anchor = offsets[m]
        b.append(text(sx(x) + dx, sy(y) + dy, f"{SHORT[m]}  {y:.1f} % / {x:.1f} %", 10.5,
                      BLUE_DARK if atlas else INK, anchor, "bold" if atlas else "normal"))
    b.append(text(R, T + 4, "better: up and to the left", 10, FAINT, "end", style="italic"))
    b.append(text(L, H - 8, "Independent test, with the dataset's state as a hint. Lines show 95 % intervals (Wilson).", 9.5, FAINT))
    return svg(W, H, b, "Finding the right place against giving wrong codes",
               "Scatter of seven methods on the independent test: right first time against wrong codes. Sudan Atlas is "
               "highest at 90.2 % right with 6.8 % wrong; lookups are near 0–2 % wrong but find 30–49 %.")


# C. What each part adds ---------------------------------------------------------------------------

def fig_c():
    W, H = 660, 380
    L, R, T, B = 64, 560, 40, 300
    steps = [("Exact official name", "Exact official", "name"),
             ("Normalised official name", "+ spelling", "rules"),
             ("Sudan Atlas without variant spellings", "+ combined", "similarity"),
             ("Sudan Atlas (as released)", "+ variant", "spellings")]
    sx = lambda i: L + 40 + (R - L - 80) * i / (len(steps) - 1)
    sy = lambda v: B - (B - T) * v / 100
    b = []
    for v in range(0, 101, 20):
        b.append(f'<line x1="{L}" x2="{R}" y1="{sy(v)}" y2="{sy(v)}" stroke="{GRID}"/>')
        b.append(text(L - 8, sy(v) + 4, f"{v} %", 10, MUTED, "end"))
    b.append(f'<line x1="{L}" x2="{R}" y1="{B}" y2="{B}" stroke="{AXIS}"/>')
    for i, (_, a, c) in enumerate(steps):
        b.append(text(sx(i), B + 20, a, 10.5, INK, "middle"))
        b.append(text(sx(i), B + 34, c, 10.5, INK, "middle"))
    b.append(f'<text transform="translate(18,{(T + B) / 2}) rotate(-90)" font-size="11" fill="{MUTED}" text-anchor="middle">'
             "Right place first time</text>")
    series = [("independent", BLUE, BLUE_DARK, "Independent test"), ("first", ORANGE, ORANGE_DARK, "First test set")]
    for test_set, color, dark, name in series:
        vals = [100 * result(test_set, m)["right"] / result(test_set, m)["should_match"] for m, *_ in steps]
        pts = " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(vals))
        b.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"/>')
        for i, v in enumerate(vals):
            b.append(f'<circle cx="{sx(i):.1f}" cy="{sy(v):.1f}" r="4.5" fill="{color}" stroke="#fff" stroke-width="2"/>')
            last = i == len(vals) - 1
            above = (test_set == "independent") != last
            nudge = (26, 4) if (test_set == "first" and i == 2) else (0, -10 if above else 18)
            b.append(text(sx(i) + nudge[0], sy(v) + nudge[1], f"{v:.1f} %", 10, dark, "middle"))
        b.append(text(sx(3) + 12, sy(vals[-1]) + (14 if test_set == "independent" else -4), name, 10.5, dark, "start", "bold"))
    b.append(text(L, H - 8, "With state hints. Each step adds one part to the step before; the last is the released matcher.", 9.5, FAINT))
    return svg(W, H, b, "What each part of the matcher adds",
               "Line chart of right-first-time for four cumulative steps, on both test sets: exact names (30.4 % and 7.1 %), "
               "spelling rules (31.5 %, 17.8 %), combined similarity (78.3 %, 77.9 %) and variant spellings (90.2 %, 94.9 %).")


# D. What happens to every name ---------------------------------------------------------------------

def fig_d():
    W, H = 680, 360
    label_w, T, row, bar_h = 190, 62, 34, 18
    p1x, p1w = label_w + 10, 260
    p2x, p2w = p1x + p1w + 30, 160
    b = []
    legend = [(BLUE, "right outcome"), (NO_ANSWER, "no code, left to the user"), (ORANGE, "wrong code")]
    lx = label_w + 10
    for color, name in legend:
        b.append(f'<rect x="{lx}" y="12" width="12" height="12" rx="2" fill="{color}"/>')
        b.append(text(lx + 17, 22, name, 10.5, INK))
        lx += 22 + len(name) * 6.1
    b.append(text(p1x, T - 12, "92 names that should match", 10.5, MUTED, weight="bold"))
    b.append(text(p2x, T - 12, "56 that should match nothing", 10.5, MUTED, weight="bold"))
    for i, m in enumerate(ORDER):
        r = result("independent", m)
        y = T + i * row
        atlas = m.startswith("Sudan Atlas (")
        b.append(text(label_w, y + bar_h / 2 + 4, SHORT[m], 10.5, INK, "end", "bold" if atlas else "normal"))
        segs1 = [(r["right"], BLUE), (r["no_answer"], NO_ANSWER), (r["wrong_place"], ORANGE)]
        non = r["names"] - r["should_match"]
        segs2 = [(non - r["matched_non_place"], BLUE), (r["matched_non_place"], ORANGE)]
        for segs, x0, w, n in ((segs1, p1x, p1w, r["should_match"]), (segs2, p2x, p2w, non)):
            x = x0
            for k, color in segs:
                if k == 0:
                    continue
                sw = w * k / n
                b.append(f'<rect x="{x:.1f}" y="{y}" width="{max(sw - 2, 1):.1f}" height="{bar_h}" rx="2" fill="{color}"/>')
                if sw > 16:
                    fg = "#ffffff" if color != NO_ANSWER else INK
                    b.append(text(x + (sw - 2) / 2, y + bar_h / 2 + 4, str(k), 9.5, fg, "middle"))
                x += sw
    b.append(text(10, H - 22, "Independent test, with state hints; counts of names. For a name that should match nothing, the right outcome", 9.5, FAINT))
    b.append(text(10, H - 8, "is no code. A wrong code is a wrong place, or any code for a name that should match nothing.", 9.5, FAINT))
    return svg(W, H, b, "What each method does with every name",
               "Stacked bars for seven methods on the independent test: how many of the 92 matchable names each gets right, "
               "leaves without a code or sends to a wrong place, and how many of the 56 non-places it wrongly gives a code.")


# E. Choosing the threshold --------------------------------------------------------------------------

def fig_e():
    W, H = 640, 470
    L, R = 70, 520
    panels = [("top1_accuracy", "Right place first time", 50, 100, 20, 0.91, "target ≥ 91 %"),
              ("false_match_rate", "Wrong codes", 0, 6, 2, 0.01, "target ≤ 1 %")]
    ths = [g["threshold"] for g in EVALUATION["grid"]["combined/hints"]]
    sx = lambda t: L + (R - L) * (t - 0.70) / 0.25
    b = []
    top = 34
    ph = 160
    for pi, (key, title, lo, hi, step, target, tlabel) in enumerate(panels):
        T = top + pi * (ph + 60)
        B = T + ph
        sy = lambda v, lo=lo, hi=hi, T=T, B=B: B - (B - T) * (v - lo) / (hi - lo)
        b.append(text(L, T - 12, title, 11, INK, weight="bold"))
        for v in range(lo, hi + 1, step):
            b.append(f'<line x1="{L}" x2="{R}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{GRID}"/>')
            b.append(text(L - 8, sy(v) + 4, f"{v} %", 10, MUTED, "end"))
        b.append(f'<line x1="{L}" x2="{R}" y1="{B}" y2="{B}" stroke="{AXIS}"/>')
        b.append(f'<line x1="{L}" x2="{R}" y1="{sy(100 * target):.1f}" y2="{sy(100 * target):.1f}" stroke="{MUTED}" stroke-dasharray="4 3"/>')
        b.append(text(R + 6, sy(100 * target) + 4, tlabel, 10, MUTED))
        b.append(f'<line x1="{sx(0.82):.1f}" x2="{sx(0.82):.1f}" y1="{T - 4}" y2="{B}" stroke="{INK}" stroke-width="1"/>')
        if pi == 0:
            b.append(text(sx(0.82) + 5, T + 6, "chosen: 0.82", 10, INK))
        for t in ths:
            b.append(text(sx(t), B + 16, f"{t:.2f}", 9.5, MUTED, "middle"))
        for hint, color, dark, name in (("hints", BLUE, BLUE_DARK, "with state hints"), ("no-hints", ORANGE, ORANGE_DARK, "without")):
            grid = EVALUATION["grid"][f"combined/{hint}"]
            pts = [(sx(g["threshold"]), sy(100 * g[key])) for g in grid]
            b.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{color}" stroke-width="2"/>')
            for x, y in pts:
                b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{color}" stroke="#fff" stroke-width="1.5"/>')
            lastx, lasty = pts[-1]
            b.append(text(lastx + 8, lasty + ((4 if hint == "hints" else 14) if key == "top1_accuracy" else (12 if hint == "hints" else -6)), name, 10.5, dark, weight="bold"))
    b.append(text((L + R) / 2, H - 26, "Threshold", 11, MUTED, "middle"))
    b.append(text(10, H - 6, "First test set (299 names), combined similarity, margin 0.05. Wrong codes are a share of all names.", 9.5, FAINT))
    return svg(W, H, b, "Choosing the threshold",
               "Two panels sharing a threshold axis from 0.70 to 0.95: right-first-time falls and wrong codes fall as the "
               "threshold rises; 0.82 is the value with the most right answers that keeps wrong codes at or under 1 % with hints.")


# F. How the matcher was tested ----------------------------------------------------------------------

def fig_f():
    W, H = 680, 330
    b = [arrow_defs()]
    b.append(text(20, 24, "Built and tuned", 11, ACCENT, weight="bold"))
    b.append(box(20, 36, 190, 70, ["First test set", "299 names, 8 datasets", "threshold chosen 1 Nov 2026"], bold_first=True, size=10.5))
    b.append(text(250, 24, "Tested once, nothing changed afterwards", 11, ACCENT, weight="bold"))
    b.append(box(250, 36, 190, 70, ["Matcher frozen", "package 0.1.4, data files", "fixed by SHA-256"], bold_first=True, size=10.5))
    b.append(box(470, 36, 190, 70, ["Protocol written", "21 Nov, before any name", "was collected"], bold_first=True, size=10.5))
    b.append(line(210, 71, 248, 71))
    b.append(line(440, 71, 468, 71))
    b.append(box(470, 132, 190, 70, ["148 new names", "16 datasets; each answered", "twice, independently"], bold_first=True, size=10.5))
    b.append(line(565, 106, 565, 130))
    b.append(box(250, 132, 190, 70, ["Reported as found", "90.2 % right first time", "6.8 % wrong codes"], fill="#eaf2fc", stroke=BLUE, bold_first=True, size=10.5))
    b.append(line(470, 167, 442, 167))
    b.append(f'<line x1="20" x2="660" y1="228" y2="228" stroke="{GRID}"/>')
    b.append(text(20, 252, "Village extension (not released)", 11, ACCENT, weight="bold"))
    b.append(box(20, 262, 190, 56, ["Protocol, 22 Nov", "800 village names with points"], dash=True, size=10.5, bold_first=True))
    b.append(box(250, 262, 190, 56, ["Close spellings: 60 right,", "48 wrong; rule needed 3 : 1"], dash=True, size=10.5,
                 fill="#fdf0e9", stroke=ORANGE))
    b.append(box(470, 262, 190, 56, ["Failed the rule", "village matching removed"], dash=True, size=10.5, bold_first=True))
    b.append(line(210, 290, 248, 290))
    b.append(line(440, 290, 468, 290))
    return svg(W, H, b, "How the matcher was tested",
               "Diagram: the first test set was used to choose the threshold; then the matcher was frozen, a protocol written "
               "and 148 new names tested once. A separate preregistered village test failed its rule and the feature was removed.")


# G. Where the spellings come from ----------------------------------------------------------------

def fig_g():
    variants = json.loads((ROOT / "data/gazetteer/variants.json").read_text())["variants"]
    osm = json.loads((ROOT / "data/gazetteer/variants_osm.json").read_text())["variants"]
    counts: dict[str, int] = {}
    for v in variants:
        for s in {s["source"] for s in v["sources"]}:
            counts[s] = counts.get(s, 0) + 1
    names = {"geonames": "GeoNames", "wikidata": "Wikidata", "cod-ab": "COD-AB alternative names",
             "review": "Added in review", "geoboundaries": "geoBoundaries"}
    rows = sorted(((names[k], v, BLUE) for k, v in counts.items()), key=lambda r: -r[1])
    rows.append(("OpenStreetMap towns (ODbL)", len(osm), ORANGE))
    W, H = 680, 330
    lw, bx, bw_max, T, row = 190, 200, 200, 44, 30
    vmax = max(v for _, v, _ in rows)
    b = [arrow_defs()]
    b.append(text(20, 26, "Spellings citing each source", 11, ACCENT, weight="bold"))
    for i, (name, v, color) in enumerate(rows):
        y = T + i * row
        b.append(text(lw, y + 13, name, 10.5, INK, "end"))
        w = bw_max * v / vmax
        b.append(f'<rect x="{bx}" y="{y}" width="{max(w, 2):.1f}" height="18" rx="2" fill="{color}"/>')
        b.append(text(bx + max(w, 2) + 6, y + 13, f"{v:,}", 10.5, INK))
    mid = T + (len(rows) - 1) * row / 2 + 9
    n_places = len(json.loads((ROOT / "data/gazetteer/places.json").read_text())["places"])
    b.append(f'<path d="M{bx - 4},{T} L{bx - 4},{T + (len(rows) - 1) * row + 18}" stroke="{AXIS}" fill="none"/>')
    b.append(box(470, mid - 40, 190, 80, ["Variant spellings", f"{len(variants):,} + {len(osm):,} = {len(variants) + len(osm):,}",
                                          "each linked to a P-code", "and reviewed"], bold_first=True, size=10.5))
    b.append(box(250, 250, 190, 50, ["Official names", f"{n_places} places, COD-AB v03"], bold_first=True, size=10.5))
    b.append(box(470, 250, 190, 50, ["Matcher", "Python and JavaScript"], fill="#eaf2fc", stroke=BLUE, bold_first=True, size=10.5))
    b.append(line(445, mid, 468, mid))
    b.append(line(565, mid + 40, 565, 248))
    b.append(line(440, 275, 468, 275))
    b.append(text(20, H - 8, "A spelling can cite more than one source. Blue: CC BY 4.0 file; orange: separate ODbL file.", 9.5, FAINT))
    return svg(W, H, b, "Where the spellings come from",
               "Bar chart of the sources of the gazetteer's variant spellings (GeoNames, Wikidata, COD-AB, review, "
               "geoBoundaries, OpenStreetMap towns), feeding the variant table that the matcher uses with the official names.")


FIGURES = {"a_flow": fig_a, "b_tradeoff": fig_b, "c_parts": fig_c, "d_outcomes": fig_d,
           "e_threshold": fig_e, "f_testing": fig_f, "g_sources": fig_g}

if __name__ == "__main__":
    for name, f in FIGURES.items():
        (OUT / f"{name}.svg").write_text(f(), encoding="utf-8")
        print("wrote", OUT / f"{name}.svg")
