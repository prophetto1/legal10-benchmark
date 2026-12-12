# Data provenance and licensing

Legal-10 is a benchmark built **on** public and licensed legal data. This repository ships the code, the specifications and two small evaluation units; it does **not** ship the corpus.

## What is included here

| Item | Content | Status |
|---|---|---|
| `datasets/legal10_3step_v1/eus/eu__1826-018` | One early U.S. Reports opinion (DOE v. WINN, 24 U.S. 380) as `p1`, its research pack as `p2`, and the runner-only ground truth | Included |
| `datasets/legal10_3step_v1/eus/eu__1826-028` | THE ANTELOPE, 24 U.S. 413, same structure | Included |
| `runs/run_20260208_080028_154291/` | Audit log, candidate state, manifest, summary for the recorded run | Included |
| `docs/specs/fdq/`, `docs/specs/` | Question specifications and MVP specifications | Included, CC BY 4.0 |

U.S. Reports opinions from the 1820s are public-domain government edicts. The citation inventory, ranking labels and depth labels derived from them are reproduced only in the small form attached to these two units.

## What is not included, and why

| Source | Owner / distributor | Why it is not redistributed |
|---|---|---|
| Supreme Court Database (SCDB), modern and legacy case files | Washington University in St. Louis; Spaeth, Epstein, Martin, Segal, Ruger and others | Its own terms and citation requirements. Download from the distributor and cite it. |
| Caselaw Access Project (CAP) opinion text, head matter and syllabi | Harvard Law School Library Innovation Lab (case.law) | CAP has its own terms, including bulk-access and rate conditions. Obtain it from the distributor. |
| Ranked citation tables (`scotus_citations_ranked`, `cap_citations_ranked`) | Derived here from SCDB, CAP and the citator edges | Derivative of licensed data; publishing them would redistribute the licence. Rebuild with `scripts/`. |
| Shepard's-derived treatment edges | Licensed citator data | Not redistributable in any form, including derived tables that reproduce treatment labels at scale. |
| `legal10-updates.duckdb` | Built locally | Contains the above; deliberately absent from the repository. |
| Fake-case tables for C-NONEXIST1 | Generated | Regenerated deterministically by the build scripts; a committed table would weaken the test. |

## Reproducing the data lane

You need your own copies of SCDB, CAP text and a treatment source, then:

1. build the citation inventory (`scripts/data_pipeline/build_citation_inventory.py`);
2. rank citations (`rank_scotus_citations.py`, `rank_cap_citations.py`);
3. label depth (`label_citation_depth.py`);
4. build research packs (`scripts/data-pipeline/legacy/rp_builder.py`), then units (`eu_builder.py`).

The wiring is documented and unfinished; see [ROADMAP.md](ROADMAP.md) v0.2. If your institution has licensed data and you want to run the full corpus, open an issue — that collaboration is exactly what this release is for.

## Privacy

No personal data is included. The recorded run contains model outputs only. There are no API keys, credentials or user records in this repository, and contributions must not add any.

## Attribution

If you publish results, cite the benchmark (see `CITATION.cff`) **and** the underlying data:

- Spaeth, H. J., Epstein, L., Martin, A. D., Segal, J. A., Ruger, T. J., & Benesh, S. C. *Supreme Court Database*, Washington University in St. Louis.
- Caselaw Access Project, Harvard Law School Library Innovation Lab, https://case.law.
