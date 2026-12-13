"""Compare the matcher with simpler methods on both test sets (docs/MATCHER_COMPARISON.md).

Every method gets the same names, the same level (state or locality) and, with hints, the same
state: the hint is resolved once, by the Sudan Atlas matcher, and the state's P-code handed to every
method, so the comparison is about matching place names, not about reading state names.

Methods, simplest first:
1. exact official name: the name as written, ignoring case and outer spaces, against the official
   English and Arabic names;
2. normalised official name: the same after Sudan Atlas's spelling rules;
3. normalised name or reviewed variant: also against the reviewed variant spellings;
4. general-purpose fuzzy matching: rapidfuzz's WRatio against the official names, with a cut-off
   chosen on the first test set by the rule used for Sudan Atlas's own threshold, and with a looser
   fixed cut-off of 70;
5. Sudan Atlas without its variant spellings (fuzzy matching on official names only);
6. Sudan Atlas as released.

A method that finds two places equally good gives no answer.
"""

import json

from rapidfuzz import fuzz, process, utils
from sudan_atlas.gazetteer import Gazetteer
from sudan_atlas.match import Matcher

from .. import config
from .evaluate import MAX_FALSE_MATCH_RATE
from .holdout import _wilson
from .testcases import load_cases

REPORT_PATH = config.ROOT / "docs" / "MATCHER_COMPARISON.md"
RESULTS_PATH = config.ROOT / "data" / "tests" / "comparison_results.json"
TEST_SETS = {"first": "match_cases.csv", "independent": "holdout_cases.csv"}
CUTOFFS = list(range(50, 101, 5))
LOOSE_CUTOFF = 70  # a looser cut-off, to show what general-purpose matching gives when it answers as often as Sudan Atlas


def _cases(name: str) -> list[dict]:
    return [c for c in load_cases(config.ROOT / "data" / "tests" / TEST_SETS[name]) if not c["notes"].startswith("UNSURE")]


def _one(pcodes) -> str | None:
    pcodes = set(pcodes)
    return next(iter(pcodes)) if len(pcodes) == 1 else None


class Methods:
    def __init__(self):
        gazetteer = Gazetteer.load()
        self.full = Matcher(gazetteer)
        self.no_variants = Matcher(Gazetteer(gazetteer.places, [], gazetteer.rules, gazetteer.version, gazetteer.sources))
        self.places = list(gazetteer.places.values())

    def allowed(self, case: dict, hints: bool) -> frozenset:
        state = self.full.resolve_state(case["state_hint"]) if hints and case["state_hint"] else None
        return self.full._allowed(int(case["level"]), state)

    def exact(self, case, allowed):
        text = case["input_name"].strip().lower()
        return _one(p["pcode"] for p in self.places if p["pcode"] in allowed
                    and text in (p["name_en"].strip().lower(), p["name_ar"].strip()))

    def normalised(self, case, allowed, variants: bool):
        found = []
        for key in self.full.normaliser.keys(case["input_name"]):
            for pcode, method in self.full._index.get(key, {}).items():
                if pcode in allowed and (variants or method == "exact"):
                    found.append(pcode)
        return _one(found)

    def fuzzy_scores(self, case, allowed) -> list[tuple[float, str]]:
        """The best WRatio per place for the name, best first."""
        choices = [(n, p["pcode"]) for p in self.places if p["pcode"] in allowed for n in (p["name_en"], p["name_ar"])]
        best: dict[str, float] = {}
        for _, score, i in process.extract(case["input_name"], [n for n, _ in choices], scorer=fuzz.WRatio,
                                           processor=utils.default_process, limit=None):
            pcode = choices[i][1]
            best[pcode] = max(best.get(pcode, 0.0), score)
        return sorted(((s, p) for p, s in best.items()), key=lambda x: (-x[0], x[1]))

    @staticmethod
    def fuzzy(scores, cutoff):
        if not scores or scores[0][0] < cutoff:
            return None
        if len(scores) > 1 and scores[1][0] == scores[0][0]:
            return None
        return scores[0][1]


def _measure(cases, answers) -> dict:
    should = [i for i, c in enumerate(cases) if c["expected_pcode"]]
    right = sum(1 for i in should if answers[i] == cases[i]["expected_pcode"])
    wrong = sum(1 for i, c in enumerate(cases) if answers[i] and answers[i] != c["expected_pcode"])
    return {"names": len(cases), "should_match": len(should), "right": right, "wrong": wrong,
            "no_answer": sum(1 for i in should if not answers[i]),
            "answered": sum(1 for a in answers if a),
            "wrong_place": sum(1 for i in should if answers[i] and answers[i] != cases[i]["expected_pcode"]),
            "matched_non_place": sum(1 for i, c in enumerate(cases) if answers[i] and not c["expected_pcode"])}


def run() -> dict:
    m = Methods()
    data = {name: _cases(name) for name in TEST_SETS}
    allowed = {(name, hints): [m.allowed(c, hints) for c in cases] for name, cases in data.items() for hints in (True, False)}
    fuzzy_scores = {k: [m.fuzzy_scores(c, a) for c, a in zip(data[k[0]], v)] for k, v in allowed.items()}

    # The general-purpose cut-off is chosen like Sudan Atlas's threshold: on the first test set with hints,
    # the most right answers with at most 1 % wrong matches.
    first = data["first"]
    grid = {cut: _measure(first, [m.fuzzy(s, cut) for s in fuzzy_scores[("first", True)]]) for cut in CUTOFFS}
    ok = [c for c, r in grid.items() if r["wrong"] / r["names"] <= MAX_FALSE_MATCH_RATE]
    cutoff = max(ok, key=lambda c: (grid[c]["right"], c)) if ok else max(CUTOFFS)

    methods = {
        "Exact official name": lambda c, a, s: m.exact(c, a),
        "Normalised official name": lambda c, a, s: m.normalised(c, a, variants=False),
        "Normalised name or reviewed variant": lambda c, a, s: m.normalised(c, a, variants=True),
        f"General-purpose fuzzy matching (WRatio, cut-off {cutoff})": lambda c, a, s: m.fuzzy(s, cutoff),
        f"General-purpose fuzzy matching (WRatio, looser cut-off {LOOSE_CUTOFF})": lambda c, a, s: None,
        "Sudan Atlas without variant spellings": lambda c, a, s: m.no_variants.match(
            c["input_name"], state_hint=c["state_hint"] if s == "hint" else None, level=int(c["level"]))["pcode"],
        "Sudan Atlas (as released)": lambda c, a, s: m.full.match(
            c["input_name"], state_hint=c["state_hint"] if s == "hint" else None, level=int(c["level"]))["pcode"],
    }
    results = {}
    for name, cases in data.items():
        for hints in (True, False):
            tag = "hint" if hints else "none"
            for label, f in methods.items():
                if label.startswith("General"):
                    cut = LOOSE_CUTOFF if "looser" in label else cutoff
                    answers = [m.fuzzy(s, cut) for s in fuzzy_scores[(name, hints)]]
                else:
                    answers = [f(c, a, tag) for c, a in zip(cases, allowed[(name, hints)])]
                results[(name, hints, label)] = _measure(cases, answers)

    _write(data, results, methods, cutoff, grid)
    RESULTS_PATH.write_text(json.dumps({"cutoff": cutoff, "results": [
        {"test_set": n, "state_hint": h, "method": l, **r} for (n, h, l), r in results.items()]}, indent=1) + "\n")
    summary = {f"{n}/{'hint' if h else 'none'}/{l}": f"{r['right']}/{r['should_match']} right, {r['wrong']} wrong"
               for (n, h, l), r in results.items()}
    print(f"comparison: cut-off {cutoff}; " + "; ".join(f"{k}: {v}" for k, v in summary.items()))
    return summary


def _cell(k: int, n: int) -> str:
    lo, hi = _wilson(k, n)
    return f"{k / n:.1%} ({lo * 100:.0f}–{hi * 100:.0f}), {k}"


def _write(data, results, methods, cutoff, grid) -> None:
    n_first, n_ind = (len(data[k]) for k in ("first", "independent"))
    s_first, s_ind = (sum(1 for c in data[k] if c["expected_pcode"]) for k in ("first", "independent"))
    lines = [
        "# Sudan Atlas compared with simpler methods", "",
        "How much does each part of the matcher add? The same names are matched by five simpler methods and by the "
        "matcher as released. Generated by `python -m pipeline compare` from `pipeline/gazetteer/compare.py`.", "",
        "## Methods", "",
        "1. **Exact official name**: the name as written, ignoring letter case and outer spaces, against the official "
        "English and Arabic names (COD-AB v03).",
        "2. **Normalised official name**: the same, after Sudan Atlas's spelling rules (Arabic letter forms, articles such "
        "as *al-* and *el-*, doubled letters, common vowel spellings, generic words such as *locality*).",
        "3. **Normalised name or reviewed variant**: also against the reviewed variant spellings of the gazetteer.",
        "4. **General-purpose fuzzy matching**: the similarity score WRatio of the widely used rapidfuzz library, "
        "against the official names, keeping the best place if it scores at least a cut-off. The cut-off "
        f"({cutoff}) was chosen on the first test set with state hints by the rule used for Sudan Atlas's own threshold: "
        "the most right answers with at most 1 % wrong matches. It is also shown with a looser cut-off of "
        f"{LOOSE_CUTOFF}, at which it answers about as often as Sudan Atlas.",
        "5. **Sudan Atlas without variant spellings**: the released matcher with the variant table removed, so its fuzzy "
        "matching sees official names only.",
        "6. **Sudan Atlas (as released)**: package 0.1.5, threshold 0.82, margin 0.05.", "",
        "Every method gets the same level (state or locality) and, with hints, the same state, resolved once from the "
        "dataset's state column by the Sudan Atlas matcher. A method that finds two places equally good gives no answer.", "",
        "## Measures", "",
        "- **Right first time**: share of the names that should match a state or locality for which the method gives "
        "the right P-code.",
        "- **Wrong matches**: share of all names for which the method gives a P-code that is wrong: a wrong place, or any "
        "place for a name that should match nothing (a village, camp, header row and so on).", "",
        "Each cell gives the share, its 95 % confidence interval (Wilson) and the count.", "",
    ]
    for name, title, n, s in (("independent", "Independent test", n_ind, s_ind), ("first", "First test", n_first, s_first)):
        note = ("148 names from 16 HDX datasets, never used to build or tune the matcher or the cut-off above "
                "(docs/MATCHER_HOLDOUT.md)." if name == "independent" else
                "299 names from 8 HDX datasets. Sudan Atlas's threshold and the fuzzy cut-off were chosen on this set, "
                "so it flatters both (docs/MATCHER_EVALUATION.md).")
        lines += [f"## {title}", "", f"{note} {s} of the {n} names should match; {n - s} should match nothing.", "",
                  "| Method | Right first time, with state | Wrong matches, with state | Right first time, no state | Wrong matches, no state |",
                  "| --- | --- | --- | --- | --- |"]
        for label in methods:
            h, o = results[(name, True, label)], results[(name, False, label)]
            lines.append(f"| {label} | {_cell(h['right'], s)} | {_cell(h['wrong'], n)} | {_cell(o['right'], s)} | {_cell(o['wrong'], n)} |")
        lines.append("")
        lines += [f"When a method answers ({title.lower()}, with state hints): how many names it answered, how many of "
                  "those answers were right, and what the wrong ones were.", "",
                  "| Method | Answered | Right, of the answers | Wrong place | Place given for a name that should match nothing |",
                  "| --- | --- | --- | --- | --- |"]
        for label in methods:
            h = results[(name, True, label)]
            share = f"{h['right'] / h['answered']:.1%}" if h["answered"] else "–"
            lines.append(f"| {label} | {h['answered']} | {share} ({h['right']}) | {h['wrong_place']} | {h['matched_non_place']} |")
        lines.append("")
    lines += ["## Choosing the fuzzy cut-off (first test set, with state hints)", "",
              "| Cut-off | Right first time | Wrong matches |", "| --- | --- | --- |"]
    for cut, r in grid.items():
        lines.append(f"| {cut} | {r['right']} of {r['should_match']} | {r['wrong']} of {r['names']} |")
    lines.append("")
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
