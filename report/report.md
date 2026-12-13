---
title: "Matching messy Sudanese place names to official codes: the Sudan Atlas matcher and its evaluation"
author:
  - "Amin Shennan · Independent researcher"
  - "ORCID [0009-0002-7561-1343](https://orcid.org/0009-0002-7561-1343) · [aminshennan@gmail.com](mailto:aminshennan@gmail.com)"
date: "Technical report, version 1, 13 December 2026 · DOI [10.5281/zenodo.25150804](https://doi.org/10.5281/zenodo.25150804)"
abstract: |
  Humanitarian data on Sudan names its states and localities in many spellings: Arabic and English, with and without articles, transliterated in different ways, as a town instead of its locality, or with typing errors. To be joined, mapped or compared, each name must be turned into the official place code (P-code) of the Common Operational Dataset of administrative boundaries (COD-AB). This report describes Sudan Atlas, an open toolkit whose matcher does this for Sudan's 18 states, the Abyei PCA area and 189 localities, and measures it. The matcher normalises a name, looks it up among official names and 1,180 reviewed variant spellings, and otherwise compares it with every allowed place using several string similarities at once. It returns a code only when the best place scores at least 0.82 and beats the next by 0.05; otherwise it asks. On an independent, preregistered test of 148 names from 16 datasets on the Humanitarian Data Exchange, never used to build or tune it, the matcher found the right place first time for 90.2 % of the names that should match (95 % interval 82–95 %), and gave a wrong match for 6.8 % of all names (4–12 %), nine of the ten for names that should have matched nothing, such as villages, camps and markets. Matching exact official names found 30.4 %; normalised names and reviewed variants 48.9 %; and a general-purpose fuzzy matcher 41.3 % at a cut-off chosen like the matcher's own threshold, or 75.0 % with 9.5 % wrong matches at a looser one, where it answers about as often as Sudan Atlas. The variants table and the combined similarity each account for a large share of the gain. Most wrong matches can be avoided by giving the state and by treating village, camp and site columns with care. An attempt to extend the matcher to village names failed a preregistered test and was removed. The toolkit, data, test sets and the code for every number in this report are openly available.
---

# 1. Introduction

Humanitarian work in Sudan is coordinated by place. Needs assessments, response monitoring ("who does what where"), food prices, displacement tracking and disease surveillance are reported by state and locality, and the common reference for these units is the Common Operational Dataset of administrative boundaries (COD-AB), maintained by the UN Office for the Coordination of Humanitarian Affairs (OCHA) [1, 2]. Each unit in the COD-AB has a place code, a *P-code*: SD15 is Aj Jazirah state, SD15034 is Al Hasahisa locality. Data that carries P-codes can be joined across organisations and drawn on a map without ambiguity.

Much data does not carry them, or carries only the name. The same locality appears as *Al Hasahisa*, *El Hasaheesa*, *Hasaheisa* and *الحصاحيصا*; *Sharg Aj Jabal* as *Sharg Jabel Marra (E JM)*; Kosti locality as the town of *Kosti*; Khartoum North as *Bahri*. Arabic has several common romanisations [3], and Sudanese usage adds its own (*Gezira* for *Jazirah*, *Gedaref* for *Al Qadarif*). Matching these names to P-codes is usually done by hand, by ad-hoc lookup tables kept by each analyst, or by general-purpose fuzzy matching, which can quietly join a name to the wrong place.

Sudan Atlas is an open toolkit for this one task. It packages the COD-AB names and boundaries of Sudan's states and localities, a gazetteer of reviewed spellings, and a matcher, as identical Python and JavaScript libraries, an MCP server for AI assistants, and a website. This report describes the data the matcher relies on (Section 2), the matcher itself (Section 3), and how well it works (Sections 4–6). It makes three contributions:

1. a matcher designed for one country's administrative names, built to abstain rather than guess;
2. an evaluation on real humanitarian data, including an independent test with a protocol fixed before any name was collected;
3. a comparison with simpler methods and an ablation, showing where the accuracy comes from and what it costs.

It also reports a negative result: an extension to village names did not meet its preregistered bar and was removed (Section 7).

# 2. Data

## 2.1 Boundaries and official names

The places are those of COD-AB Sudan, version 3 (v03), published on the Humanitarian Data Exchange (HDX) [2]: 18 states, the Abyei PCA area (an administrative area under special status, treated as a first-level unit), and 189 localities. For each place the gazetteer keeps its P-code, level (1 for states and Abyei, 2 for localities), English and Arabic names, parent state and a point inside it (Table 1).

: Table 1. The gazetteer.

| File | Content | Records |
| --- | --- | --- |
| `places.json` | P-code, level, English and Arabic names, parent, a point inside the place | 19 first-level units, 189 localities |
| `variants.json` | Other spellings, each with its sources (CC BY 4.0) | 573 spellings (488 English, 85 Arabic) |
| `variants_osm.json` | Town names from OpenStreetMap (ODbL) | 607 spellings |
| `normalisation.json` | Hand-written rules that turn a name into matching keys | Arabic and Latin rule sets |

## 2.2 Variant spellings

Variant spellings come from sources independent of the test data: GeoNames [4] (416 spellings, including towns of 10,000 people or more), Wikidata [5] (154), the alternative names in COD-AB itself (12), geoBoundaries [6] (1), and five added by hand; a spelling found in several sources cites them all. A further 607 town names come from OpenStreetMap places tagged *city* or *town*, through the Humanitarian OpenStreetMap Team export on HDX; they are kept in a separate file because of their licence.

An external record is linked to a P-code before its names are used. Within its parent state or near its location, its name must be similar to the place's (a similarity of at least 0.80) and clearly ahead of the next place (by 0.10); anywhere else in the country it must be near-identical (0.92). geoBoundaries features link by position and Wikidata states by their ISO 3166-2 codes. Records that do not link clearly are reported, not guessed.

Town names need care, because people often write the town and mean the locality. A town is linked to the nearby localities whose names begin with it (*Nyala* to both Nyala Shimal and Nyala Janoub, so it stays ambiguous without more information); otherwise to a nearby locality it is named like (within 30 km, so that a seat just over a border still links to its namesake); otherwise not at all if another locality in the same state has a similar name; otherwise to the locality that contains it. A variant equal to another place's official name is dropped, so that no official name becomes ambiguous.

Every spelling was reviewed against the boundaries and the source data. Review decisions (spellings kept, rejected or added, towns shared by two localities because they lie on the boundary) are stored in a file applied on every rebuild, so they survive changes to the sources.

## 2.3 Normalisation rules

The rules turn a name into one or more keys. Arabic letter forms are unified (forms of *alif*, *ta marbuta*, *alif maqsura*), the article *al-* removed, and vowel marks and invisible direction marks dropped. Latin text is lower-cased, accents and articles (*al*, *el*, *ad*, *ash* …, also when written joined to the word) removed, doubled letters collapsed and common spelling pairs unified (*ou*/*u*, *ei*/*ai*, *aw*/*au*). Generic words (*state*, *locality*, *town*, *camp*, *ولاية*, *محلية*) are dropped, and descriptive words translated to the form used in official names (*north* and *shimal* to *shamal*, *rural* to *reifi*, *city* to *madinat*). A separate test file pins down the rules for both languages.

# 3. The matcher

A call names the place, and optionally its level and its state: `match("El Hasaheesa", state_hint="Al Gezira", level=2)`. The matcher (Figure 1):

1. **normalises** the name into keys (Section 2.3);
2. **limits** the candidates: a level keeps only states or only localities, and a state hint (a P-code or a state name in any spelling, itself resolved by the matcher) keeps only that state and its localities;
3. **looks up** each key among the official names (score 1.0, method *exact*) and the variant spellings (score 0.98, method *variant*);
4. otherwise **scores** the name against every candidate with a *combined* similarity (method *fuzzy*);
5. **decides**: the best candidate is returned only if it scores at least the threshold (0.82) *and* beats the runner-up by the margin (0.05). Otherwise no code is returned, the method is *ambiguous* or *none*, and the three best candidates are listed for a person to choose from.

![**Figure 1.** How a name is matched, with a real example. A name that fits two places equally well, such as *Gallabat*, gets no code: the user chooses.](figures/a_flow.svg)

The combined similarity is the largest of five views of two keys, each between 0 and 1:

- the normalised Levenshtein similarity [7] of the two keys;
- the same with the words of each key sorted, for word order (*Shamal Al Gezira* and *Al Gezira Shamal*);
- the same with spaces removed (*Um Ruwaba* and *Umm Rawaba*, *Abu Zabad* and *Abuzabad*);
- 0.9 times the similarity of their consonant skeletons, for vowels written differently or not at all (*Qallabat* and *Galabat*);
- 0.9 when every word of the shorter key appears in the longer (*Um Dam* and *Um Dam Haj Ahmed*), and 0.81 when this holds for their skeletons (*Khashm Ghirba* in *Reifi Khashm Elgirba*), with a minimum length so that short words do not match on their own.

A key may also match a part of the name, such as *Bahri* in *Khartoum North (Bahri)*, at a small penalty (×0.97) so that a match on the whole name ranks first.

The weights, the threshold and the margin were set on the first test set (Section 4.1). On 1 November 2026, before the threshold was chosen, accuracy targets were fixed: at least 91 % of names matched to the right place first time, the right place among the top three for at least 98 %, and wrong matches for at most 1 % of all names, with state hints. The threshold is the value with the most right answers that meets the wrong-match target.

The Python and JavaScript matchers are written to give identical results on the same data, and a parity test checks that they do.

# 4. Evaluation

## 4.1 Test sets

**First test set.** 299 names from 8 HDX datasets: refugee populations by site, people reached by locality, schools, flood damage, food insecurity, displacement tracking, a 3W table and the COD tabular data. Most are names that are not an official spelling, sampled to test the hard part; some are official spellings, and 46 are names that should match nothing (camps, total rows, column headers). The answer for each name was set from the dataset's own P-code where it had one (51 names), and otherwise from the nearest official name in the stated state, accepted only after review against the boundaries and the source. The threshold and weights were chosen on this set, so its results describe the set and are not an independent estimate.

**Independent test.** A protocol was written on 21 November 2026, before any name was collected [8]. It froze the matcher (package 0.1.4) and its data files by SHA-256 hash, and fixed the sources (public Sudan datasets on HDX not used by the first test and not a source of any spelling), the sampling (distinct names from state, locality and site columns, at most 60 per dataset, with a fixed random seed), the rules for answers, and the measures, to be reported whatever they were. Each name was answered twice, independently, without seeing the matcher's answer or the dataset's P-code, with a third review for any disagreement; the two answers agreed on all 150 names, so none was needed. Where a dataset gave its own P-code, that code was the answer unless plainly wrong (1 was). A town counts as its locality when it is the locality's seat or namesake; villages, camps, markets, sites, totals and headers should match nothing. Two names that both reviews marked as unsure were left out.

One amendment was made before any name was answered or matched: the first eleven datasets held only 57 names that were not official spellings, too few to measure the hard part, so eight more datasets were added and site names were capped at 15 per dataset. The final set has 148 names from 16 datasets: 92 should match a state or locality and 56 should match nothing.

## 4.2 Measures

- **Right first time**: of the names that should match, the share for which the matcher returns the right P-code.
- **Right in the top three**: of the same names, the share for which the right place is among the three best candidates, whether or not a code is returned. This is what a person choosing from the suggestions would see.
- **Wrong matches**: of *all* names, the share for which the matcher returns a code that is wrong, either a wrong place or any place for a name that should match nothing.
- **Left for the user**: names for which no code is returned.

Each share is given with a 95 % Wilson score interval [9]. Every measure is reported with the dataset's state as a hint and without one.

## 4.3 Methods compared

To show where the accuracy comes from, every name was also matched by simpler methods (Table 2). All methods get the same level and, with hints, the same state, resolved once by the Sudan Atlas matcher and passed to every method as a P-code, so the comparison is about matching place names, not about reading state names. A method that finds two places equally good gives no answer.

: Table 2. Methods compared.

| Method | What it does |
| --- | --- |
| Exact official name | The name, ignoring letter case and outer spaces, against the official English and Arabic names |
| Normalised official name | The same after the normalisation rules of Section 2.3 |
| Normalised name or variant | Also against the reviewed variant spellings |
| General-purpose fuzzy matching | The *WRatio* similarity of the RapidFuzz library [10] against the official names; the best place if it scores at least a cut-off |
| Sudan Atlas without variants | The released matcher with the variant table removed |
| Sudan Atlas | The released matcher, package 0.1.5 |

The cut-off for general-purpose fuzzy matching was chosen as the matcher's threshold was: on the first test set with hints, the value (in steps of 5) with the most right answers and at most 1 % wrong matches. That value is 90. It is also shown at 70, a looser cut-off at which it answers about as often as Sudan Atlas does.

Package 0.1.5 gives the same figures on the independent test as the frozen 0.1.4 did when the test was first reported.

# 5. Results

## 5.1 Accuracy

: Table 3. Sudan Atlas on both test sets. Shares with 95 % intervals.

| Test set | State hint | Right first time | Right in top three | Wrong matches | Left for user |
| --- | --- | --- | --- | --- | --- |
| Independent (148 names) | yes | 90.2 % (82–95), 83 of 92 | 94.6 % (88–98) | 6.8 % (4–12), 10 of 148 | 8 |
| Independent | no | 91.3 % (84–96), 84 of 92 | 97.8 % (92–99) | 9.5 % (6–15), 14 of 148 | 6 |
| First (299 names) | yes | 94.9 % (91–97), 240 of 253 | 99.6 % | 0.0 % (0–1), 0 of 299 | 13 |
| First | no | 85.0 % (80–89), 215 of 253 | 98.0 % | 2.3 % (1–5), 7 of 299 | — |

On the independent test, with the state as a hint, the matcher found the right place first time for 90.2 % of names, against 94.9 % on the first set; the intervals overlap, and the drop is what one expects when a threshold is chosen on one set and measured on another. Wrong matches rose from none to 6.8 %, which is the main finding of the independent test (Section 6).

Official spellings are common in real data. Across every distinct state and locality name in the 16 independent datasets, 71.0 % of 276 were already an official spelling. The test sets deliberately draw mostly on the remaining names, so their figures describe the hard part of a typical file, not the whole of it. On the 25 official spellings in the independent test the matcher was right first time for 92.0 % (the other two carry a wrong state in their source data and were left to the user), and on the 67 other spellings for 89.6 %, with one wrong place.

## 5.2 Comparison with simpler methods

: Table 4. Independent test (92 names should match, 56 should match nothing).

| Method | Right first time, state hint | Wrong matches, state hint | Right first time, no hint | Wrong matches, no hint |
| --- | --- | --- | --- | --- |
| Exact official name | 30.4 % (22–40) | 0.0 % (0–3) | 31.5 % (23–42) | 0.0 % (0–3) |
| Normalised official name | 31.5 % (23–42) | 1.4 % (0–5) | 33.7 % (25–44) | 1.4 % (0–5) |
| Normalised name or variant | 48.9 % (39–59) | 2.0 % (1–6) | 51.1 % (41–61) | 2.0 % (1–6) |
| Fuzzy matching, cut-off 90 | 41.3 % (32–52) | 1.4 % (0–5) | 43.5 % (34–54) | 3.4 % (1–8) |
| Fuzzy matching, cut-off 70 | 75.0 % (65–83) | 9.5 % (6–15) | 69.6 % (60–78) | 14.2 % (9–21) |
| Sudan Atlas without variants | 78.3 % (69–85) | 4.1 % (2–9) | 78.3 % (69–85) | 5.4 % (3–10) |
| **Sudan Atlas** | **90.2 % (82–95)** | **6.8 % (4–12)** | **91.3 % (84–96)** | **9.5 % (6–15)** |

: Table 5. First test set (253 names should match, 46 should match nothing). The threshold and the fuzzy cut-off were chosen on this set.

| Method | Right first time, state hint | Wrong matches, state hint | Right first time, no hint | Wrong matches, no hint |
| --- | --- | --- | --- | --- |
| Exact official name | 7.1 % (5–11) | 0.0 % (0–1) | 7.1 % (5–11) | 0.0 % (0–1) |
| Normalised official name | 17.8 % (14–23) | 0.0 % (0–1) | 17.0 % (13–22) | 0.0 % (0–1) |
| Normalised name or variant | 54.9 % (49–61) | 0.0 % (0–1) | 49.0 % (43–55) | 0.0 % (0–1) |
| Fuzzy matching, cut-off 90 | 26.5 % (21–32) | 0.7 % (0–2) | 20.9 % (16–26) | 2.0 % (1–4) |
| Fuzzy matching, cut-off 70 | 70.0 % (64–75) | 4.0 % (2–7) | 54.5 % (48–61) | 12.7 % (9–17) |
| Sudan Atlas without variants | 77.9 % (72–83) | 0.3 % (0–2) | 69.2 % (63–75) | 1.3 % (1–3) |
| **Sudan Atlas** | **94.9 % (91–97)** | **0.0 % (0–1)** | **85.0 % (80–89)** | **2.3 % (1–5)** |

Four points stand out.

**Lookup alone finds about half.** Exact official names found under a third of the independent names and normalised names with the reviewed variants under half (48.9 %), almost without error. These methods are safe but leave most of the hard names unmatched. (Exact matching does slightly better *without* the hint, because three names in the independent test carry a wrong state in their source data; Section 6.)

**Each part of the matcher adds a large step.** Adding the combined similarity to normalisation, without variants, raised right-first-time on the independent test from 31.5 % to 78.3 %; adding the variants raised it again to 90.2 %. On the first set the steps are 17.8 %, 77.9 % and 94.9 %. The variants alone reach 48.9 % and the similarity alone 78.3 %; together they reach 90.2 % (Figure 2).

![**Figure 2.** Right place first time as each part of the matcher is added, with state hints. Each step adds one part to the step before; the last is the released matcher.](figures/c_parts.svg)

**A general-purpose fuzzy matcher must choose between finding and being right.** At the cut-off chosen by the same rule as the matcher's threshold, WRatio found 41.3 %; loosened to 70, it found 75.0 % but gave 14 wrong matches (9.5 %), and 21 (14.2 %) without hints. At a similar number of answers (83 against 93), Sudan Atlas was right 14 more times with 4 fewer wrong matches (Figure 3).

![**Figure 3.** Finding the right place against giving wrong matches: every method on the independent test, with state hints. Table 4 gives each value with its 95 % interval.](figures/b_tradeoff.svg)

**The gain is not free.** On the independent test, Sudan Atlas gave more wrong matches (6.8 %) than the lookup methods (at most 2.0 %), and its answers were right 89.2 % of the time, against 93.8–100 % for the methods that answer less often (Figure 4). On the first set, where its threshold was chosen, it made no wrong matches at all.

![**Figure 4.** What each method does with every name in the independent test, with state hints. Left: the 92 names that should match a state or locality. Right: the 56 that should match nothing, for which no code is the right answer. A wrong match is a wrong place, or any code for a name that should match nothing.](figures/d_outcomes.svg)

# 6. Failure analysis

Every failure on both test sets is listed, with its cause, in the toolkit's evaluation reports [8, 11]. On the independent test with hints there were 18 (Table 6).

: Table 6. Failures on the independent test, with state hints.

| Kind | Names | Examples |
| --- | --- | --- |
| A code for a name that should match nothing | 9 | Village names from an assessment with no state column (*Dar alsalam*, *Albuhayra*); markets and a camp named after their town (*Ad-Damar Market*, *Mornie camp*); an old combined unit (*Central Jabal Mara/Golo/Rokoro*) |
| Wrong place | 1 | *Al Gedaref Rural* matched to the city locality, not the rural one |
| No answer: wrong state in the data | 3 | *Ghibaish* listed under North Kordofan; it is in West Kordofan |
| No answer: low score, another place ranked higher, or a tie | 5 | *Sharg Jabel Marra (E JM)* at 0.81; *Refy Kassala* tied between two Kassala localities |

**Wrong matches come from names that are not states or localities.** Nine of the ten wrong matches went to names that should match nothing. Five are village and block names from one assessment that gives no state: without a state, a village called *Dar alsalam* or *Albuhayra* reads as, or resembles, a locality somewhere in the country. Three are markets and a camp named after their town, which the matcher placed in that town's locality; the test's rules count them as wrong, but many users would want exactly that answer. The first test set's 46 non-matching names were mostly camps whose names do not resemble localities, which is why it showed no wrong matches. The practical lesson is to pass the state whenever the data has it, and to treat names from village, camp, market or site columns with care.

**Misses are mostly safe.** A name with no answer is shown to the user with its three best candidates, and for 94.6 % of the names that should match, the right place is among the top three. Three misses came from a state written wrongly in the source data: the matcher trusts the hint and does not look in other states. The others are near misses (*Sharg Jabel Marra* scores 0.81 against a threshold of 0.82), cases where another place scores higher, or true ties, where asking is the intended behaviour.

On the first set, all 13 failures were misses, not wrong matches: 10 names whose right place ranked first but below the threshold (*Al Debab* at 0.80, *Al Gawz* at 0.75), 2 where another locality scored higher, and 1 tie (*Nyala* municipality, which spans two localities).

# 7. A negative result: village names

Many datasets give a village, not a locality, and a natural extension is to match the village and return the locality that contains it. This was built and tested before release, and removed.

The extension added a gazetteer of villages compiled from public sources (among them GeoNames, OCHA's settlement and camp lists, OpenStreetMap, Overture Maps and Wikidata) and two ways to use it: exact village names, and, with a state hint, close spellings of village names within that state (threshold 0.80, margin 0.10). It was tested under a protocol written on 22 November 2026, before any test case was built, with the matcher and data frozen by hash. The test drew 800 village and site names with coordinates from three HDX datasets that were not sources of the village data; the right answer for each was the locality containing its point.

: Table 7. Village matching: 800 names, right locality given its point.

| Setting | Right locality | Wrong locality | Asked | Not found |
| --- | --- | --- | --- | --- |
| Exact and close spellings, state hint | 53.2 % (50–57) | 10.4 % (8–13) | 18.4 % | 18.0 % |
| Exact and close spellings, no hint | 37.0 % (34–40) | 11.0 % (9–13) | 17.1 % | 34.9 % |
| Exact village names only, state hint | 45.8 % (42–49) | 4.4 % (3–6) | 5.2 % | 44.6 % |
| No village data, state hint | 10.0 % (8–12) | 4.2 % (3–6) | 0.2 % | 85.5 % |

The protocol kept the close-spelling step only if it gave at least three right localities for each wrong one. On the 213 names where it changed the answer, it gave 60 right, 48 wrong and asked about 105, so it failed. Most of its errors came from comparing consonant skeletons, which, among tens of thousands of short village names, are too often shared by different places. Exact village names alone did better than no village data (45.8 % against 10.0 % right, with similar wrong rates) but left almost half the names unmatched and still gave a wrong locality for 1 name in 23. Village names repeat across Sudan, and the sources disagree on spellings and positions. This was judged not accurate enough to ship, and village matching was removed from the toolkit entirely. The released matcher handles states and localities only; its town names (Section 2.2) are limited to towns large enough to be well documented.

# 8. Limitations

- **Small test sets.** The independent test has 92 names that should match and 56 that should not; the intervals in Tables 3 and 4 are wide, and differences of a few points between methods are not significant. Per-dataset figures rest on very few names.
- **The first set is not independent.** The threshold, margin and similarity weights were chosen on it, and the variant spellings were reviewed while it was in use, so it flatters Sudan Atlas (and the fuzzy cut-off). Its answers were partly proposed from the nearest official name and then reviewed, which may also favour similarity-based methods. Only the independent test should be read as an estimate of accuracy on new data.
- **The sample is weighted to hard names.** Both sets draw mostly on names that are not official spellings. On a typical file, where about 70 % of names are official spellings, accuracy is higher than these figures and the share of wrong matches depends heavily on how many village and site names the file contains.
- **Simple baselines.** The comparison uses simple, reproducible methods. It does not include commercial geocoders, trained models or other tools built for place names, which may do better.
- **Answers can be wrong.** Answers were set by independent double review, with full agreement, but both reviews drew on the same kind of sources and could share a mistake. Every answer is published with its reason so that it can be checked and challenged.
- **One country, one level of detail, one boundary version.** The matcher is built for COD-AB Sudan v03 and its 189 localities. Sudan's administrative units have changed repeatedly, and data reported on older units (provinces, former localities, combined units) cannot always be matched to a single current place. The normalisation rules and variants are specific to Sudanese names.
- **Single author.** The toolkit, test protocols and report were prepared by one person; there has been no external review.

# 9. Conclusion

Matching Sudanese state and locality names to P-codes is mostly a problem of spelling, and a matcher built for it does much better than general tools. On names it had never seen, Sudan Atlas found the right place first time for 90 % of those that should match, against under half for lookups of official names and variants, and it did so with fewer wrong matches than a general-purpose fuzzy matcher answering as often. Two parts carry most of the gain: a similarity built for transliterated names, and a reviewed table of variant spellings. Its weak point is names that are not states or localities, which it can match to a locality with a similar name. Users should give the state whenever the data has it, review the names it asks about, and take care with village, camp and site columns. Village names need a different approach: a test of one failed and it was not released.

# 10. Availability

The toolkit is released under the MIT licence and archived on Zenodo [12]; this report describes package version 0.1.5. It is available from PyPI and npm as `sudan-atlas`, and its source, data and test sets are at https://github.com/aminshennan/sudan-atlas. The boundaries and official names follow COD-AB Sudan (CC BY 3.0 IGO) [2]; the gazetteer's variant spellings are CC BY 4.0, and its OpenStreetMap town names ODbL (© OpenStreetMap contributors). The test sets list, for every name, its dataset, file and column on HDX and the reason for its answer (`data/tests/match_cases.csv`, `data/tests/holdout_cases.csv`). Every number in Tables 3–6 and Figures 2–4 is produced by the toolkit's pipeline (`python -m pipeline evaluate`, `holdout` and `compare`), whose reports are in `docs/`. The village-matching code and its test (Section 7) are not part of the released toolkit; their results are reported here for completeness. This report is licensed under CC BY 4.0; its source, figures and build script are in `report/` in the same repository.

# Use of AI tools

The software, the analyses and the drafting of this report were done with the help of an AI coding assistant (Claude Code, by Anthropic). The author directed the work, made the design and release decisions, and is responsible for the content.

# References

[1] Inter-Agency Standing Committee. *IASC Guidelines: Common Operational Datasets (CODs) in Disaster Preparedness and Response*. Endorsed by the IASC Working Group, 1 November 2010.

[2] UN OCHA. *Sudan – Subnational Administrative Boundaries* (COD-AB, version 3). Humanitarian Data Exchange. https://data.humdata.org/dataset/cod-ab-sdn

[3] N. Habash, A. Soudi, T. Buckwalter. On Arabic transliteration. In A. Soudi, A. van den Bosch, G. Neumann (eds.), *Arabic Computational Morphology: Knowledge-based and Empirical Methods*, Springer, 2007, pp. 15–22. https://doi.org/10.1007/978-1-4020-6046-5_2

[4] GeoNames geographical database. https://www.geonames.org

[5] D. Vrandečić, M. Krötzsch. Wikidata: a free collaborative knowledgebase. *Communications of the ACM* 57(10):78–85, 2014. https://doi.org/10.1145/2629489

[6] D. Runfola et al. geoBoundaries: a global database of political administrative boundaries. *PLOS ONE* 15(4):e0231866, 2020. https://doi.org/10.1371/journal.pone.0231866

[7] V. I. Levenshtein. Binary codes capable of correcting deletions, insertions, and reversals. *Soviet Physics Doklady* 10(8):707–710, 1966. Russian original: *Doklady Akademii Nauk SSSR* 163(4):845–848, 1965.

[8] Sudan Atlas. Independent test of the matcher: protocol and results. `docs/MATCHER_HOLDOUT.md` in [12].

[9] E. B. Wilson. Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association* 22(158):209–212, 1927. https://doi.org/10.1080/01621459.1927.10502953

[10] M. Bachmann. RapidFuzz: rapid fuzzy string matching (Python library, version 3.14). https://github.com/rapidfuzz/RapidFuzz

[11] Sudan Atlas. Matcher evaluation (first test set). `docs/MATCHER_EVALUATION.md` in [12].

[12] A. Shennan. *Sudan Atlas toolkit*, version 0.1.5. Zenodo. https://doi.org/10.5281/zenodo.24191931
