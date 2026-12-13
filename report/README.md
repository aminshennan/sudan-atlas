# Technical report

*Matching messy Sudanese place names to official codes: the Sudan Atlas matcher and its evaluation* (version 1, December 2026).

| File | What it is |
| --- | --- |
| `report.md` | The text (Pandoc Markdown) |
| `sudan-atlas-technical-report.pdf` | The built report |
| `figures/make_figures.py` | Draws Figures 1–4 as SVG from `data/tests/comparison_results.json` |
| `style.css`, `fonts/` | The website's theme; Inter, Inter Tight and JetBrains Mono under the SIL Open Font Licence (`fonts/OFL-*.txt`) |
| `build.sh` | Builds the PDF with Pandoc and Chromium (Playwright) |

To rebuild everything from the test sets: `make compare report`.

The report is licensed under CC BY 4.0. Its numbers come from `docs/MATCHER_EVALUATION.md`, `docs/MATCHER_HOLDOUT.md` and `docs/MATCHER_COMPARISON.md`, except the village test in Section 7, whose code is not in the released toolkit.

## Posting on Zenodo

| Field | Value |
| --- | --- |
| Resource type | Publication → Report (or Preprint) |
| Title | Matching messy Sudanese place names to official codes: the Sudan Atlas matcher and its evaluation |
| Creator | Shennan, Amin · ORCID 0009-0002-7561-1343 · Independent researcher |
| Description | The abstract from `report.md` |
| Licence | Creative Commons Attribution 4.0 International |
| Keywords | Sudan; P-codes; place names; gazetteer; toponym matching; Arabic transliteration; fuzzy matching; humanitarian data; COD-AB; evaluation |
| Related works | *Is supplemented by* the toolkit DOI, 10.5281/zenodo.24191931 (software) |
| Version | 1 |

The report's DOI is [10.5281/zenodo.25150804](https://doi.org/10.5281/zenodo.25150804); it is on the title page. For a new version, use "New version" on that Zenodo record, update the date and version line in `report.md`, rebuild, and upload the new PDF.
