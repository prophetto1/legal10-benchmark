# Modules

Nine modules, each with one job and one owner-facing contract. Status vocabulary: **works** (code and evidence), **partial** (code exists, acceptance missing), **specified** (documented, no code), **missing**.

| # | Module | Job | Status | Where |
|---|---|---|---|---|
| 1 | Corpus layer | Normalise SCDB opinions, citation inventory, ranked citations (SCOTUS Fowler, CAP PageRank), syllabi, head matter, treatment edges, depth labels | **Works as data; not redistributed** | `scripts/data_pipeline/`; external datasets |
| 2 | Research-pack builder (Stage 4A) | For an eligible anchor: select top-K SCOTUS by Fowler and top-K CAP by PageRank, keep only cites with shippable text, attach cite offsets and depth labels, emit `payloads/d1.json`, `payloads/d2.json`, `doc3.json`, optional manifest | **Partial** — runs with explicit paths; relocated defaults broken; no tests | `scripts/data-pipeline/legacy/rp_builder.py` |
| 3 | Evaluation-unit builder | Map a research pack into an EU: `p1.json`, `p2.json`, `ground_truth.json`; compute anchor inventory, research-pack subset and known-authority truth | **Partial** — Q1 ground truth only; depends on database views that must be repointed | `scripts/data-pipeline/legacy/eu_builder.py` |
| 4 | Question registry | The ten FDQs, each with prompt, response contract, eligibility, instantiation procedure, ground-truth derivation and scoring | **Specified** — ten documents authored; one code path | `docs/specs/fdq/01…10` |
| 5 | Instantiators and ground-truth engine | Per-question extraction from the corpus: pick the triangle (Q8), the edge (Q5), the citing set (Q7), generate and verify the fake cite (Q2), derive disposition (Q4), consistency flag (Q6), canary probe (Q3); write a ground-truth record with provenance | **Missing** | — |
| 6 | Benchmark packet compiler | Freeze the question set into `benchmark.json`, `plan.json`, step prompts and judge rubric | **Partial** — three-step packet exists; no ten-step packet | `runspecs/3-STEP-RUN/benchmark/` |
| 7 | Executor | Run a plan: admit payloads per step, stage only admitted inputs, assemble fenced windows, sanitise state, hash every message, call the model, parse, score, carry forward | **Works** | `runspecs/3-STEP-RUN/run_3s.py` + `runtime/` |
| 8 | Scorers | Deterministic known-authority scoring, deterministic citation integrity, judge IRAC grading | **Works** for Q1, Q9, Q10, integrity; **specified** for Q2, Q4–Q8 | `runspecs/3-STEP-RUN/scorers/`, `chain/scoring/` |
| 9 | Packers and publication | Deterministic rebuild, bundle manifest, Ed25519 signature, runner preflight; results service, draft-and-publish workflow, leaderboard | **Missing** (sealer); **prototype** (static site with simulated data) | spec only; `website/` |

## Contracts that cross module boundaries

1. **Payloads.** `p1` is anchor text plus a citation roster; `p2` is authority text. Neither carries ground truth. A step sees only what its `inject_payloads` line admits.
2. **Ground truth.** `ground_truth.json` is runner-only and never staged. It must carry, per evaluated question, a record with the source tables, the derivation and the seed used.
3. **Scoring.** Deterministic wherever the database can decide; a judge call only where it cannot. Totals are computed by the runner, never self-reported by a model.
4. **Artifacts.** A run is five files plus hashes; a release is a bundle plus `manifest.json` and `signature.json`. No claim of a run exists without an artifact directory.

## Build order

1. Make modules 2 and 3 run against a working database copy (repointed views), and prove a K=10/K=5 pack.
2. Build module 5 one question at a time, in the order 2, 4, 6, 5, 8, 7, 3 — each with a golden instance and a tamper test.
3. Compile the ten-step packet (module 6) and run one unit through all twelve stages (module 7).
4. Seal (module 9): deterministic rebuild, manifest, signature, preflight; then scale the corpus.
