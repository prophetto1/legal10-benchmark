# Contributing

Thanks for looking. This benchmark is deliberately specified before it is finished, so there is real work available at every level — most of it is one question at a time.

## The single most useful contribution

**Implement one diagnostic question end to end.** Questions 2, 4, 5, 6, 7 and 8 are specified and unowned. A complete contribution is:

1. an **instantiator** — the query or algorithm that prepares the question for one evaluation unit;
2. a **ground-truth writer** — the deterministic answer, with sources and seed recorded;
3. a **scorer** — exact, reproducible, and failing loudly on malformed input;
4. a **golden instance** — one unit with a hand-checked expected result;
5. a **tamper test** — a deliberately corrupted input that must fail closed.

Follow the question template in [`docs/specs/fdq/00-TEMPLATE-v2.md`](docs/specs/fdq/00-TEMPLATE-v2.md). One question per pull request. If the specification is ambiguous, open an issue first — ambiguity is a finding, not an obstacle.

## Other useful contributions

- **A model run** on the two golden units, with the model identifier pinned and the run manifest attached. Open a "model run" issue; do not commit run directories.
- **Scoring corrections** where the written FDQ and the code disagree. Bring the test that proves the disagreement.
- **Documentation fixes** — especially where this repository claims more than the code does. That is a bug.
- **Reproduction reports** from a clean machine. If the quickstart fails for you, that is the most valuable issue you can file.

## Not accepted

- Corpus data, ranked-citation tables, syllabi text, head matter, or any Shepard's-derived table. These are licensed third-party data and are never committed here.
- Model outputs from other benchmarks, or anything that could contaminate the evaluation set.
- Changes that make a step pass by weakening the check. Fail-closed is the product.

## Process

1. Open an issue using the closest template: new question, model run, or bug.
2. Fork, branch, keep the change to one concern.
3. Sign off every commit (`git commit -s`). This project uses the Developer Certificate of Origin 1.1 — no CLA.
4. Open the pull request with: what changed, the evidence (test output or artifact path), and what you did **not** verify.
5. Review looks for one thing above all: does the claim match the artifact?

## Style

- Python 3.11+, standard library where possible; `duckdb`, `pyarrow` and provider SDKs only where the data lane needs them.
- Deterministic output: sorted keys, fixed ordering, no timestamps in compared artifacts.
- No secrets in code, tests or fixtures. No network in tests.
- Every scorer returns a record with the rule applied and the inputs it saw.

## Conduct

Be direct about the work and generous with the person. Disagreement about a scoring rule is welcome; contempt is not. Maintainers may close contributions that overstate results rather than argue about them.

## Licence of contributions

Code contributions are accepted under [MIT](LICENSE); documentation contributions under CC BY 4.0. By signing off you confirm you have the right to contribute the work.
