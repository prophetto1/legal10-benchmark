# Roadmap

Five versions. Each one has a definition of done that is an artifact you can point at, not a percentage. Nothing moves version until the gate passes.

## v0.1 — Research preview (current)

**Theme:** publish the specification and the one slice that actually runs.

Ships: ten FDQ specifications, the three-step benchmark packet, runner, scorers, the two golden units, the recorded February run, module map, this roadmap.

Gate: repository public; one recorded run replayable from committed inputs; every status claim in the README backed by a file.

Not in scope: live rerun, questions 2–8, sealing, scale.

## v0.2 — Reproducibility (next)

**Theme:** make one correct unit reliable before making many.

Work:

1. Repoint the database views to the local corpus layout (in a working copy, never the archive) and document the setup.
2. Fail-closed output-contract validation: validate each step's JSON against `output_schema` before carry-forward; a missing required field (e.g. `citations`) fails the step.
3. Staged-byte message assembly: prove the audit hash is a hash of the exact bytes sent.
4. Generic payload placeholders (`{p1.*}` / `{p2.*}`), and "unadmitted payload reference = error".
5. Fix the known-authority citation-format contract (bare nominative reporters), so the score measures the model, not the regex.
6. Generate 20 development units, including at least five with a full K=10 SCOTUS + K=5 CAP pack.
7. Declare `anthropic` in requirements; pin the model identifiers used.

Gate: 20 units build twice with byte-identical output; one run per unit completes with valid contracts; a deliberately malformed answer is rejected with an auditable reason.

## v0.3 — The full chain

**Theme:** ten questions, twelve stages, one artifact.

Work:

1. Instantiate and score Q2 (C-NONEXIST1, with the fake-cite collision precheck), Q4 (FACT-EXTRACT), Q6 (VALIDATE-AUTH), Q5 (DISTINGUISH), Q8 (TRANSITIVE), Q7 (UNKNOWN-AUTH); Q3 (CANARY) last, after its ground-truth decision.
2. Compile the ten-step benchmark packet from `docs/specs/fdq/` and the AG10 baseline document.
3. Run one unit through all ten questions plus judge and integrity; publish the artifact.

Gate: a twelve-stage run directory with per-step records, audit hashes, deterministic scores for Q1 and Q2/Q4–Q8, judge scores for the IRACs, and no ground-truth leakage in staged bytes.

## v0.4 — Sealed release (M1)

**Theme:** a third party can verify the package without trusting the author.

Work:

1. Deterministic EU and pack rebuild (fixed timestamps, stable ordering).
2. Bundle `manifest.json` (SHA-256 per file) and detached Ed25519 `signature.json`.
3. Runner preflight: refuse to run on a hash mismatch or bad signature.
4. Build 200 units; publish the bundle and the public verification key.

Gate: the five M1 acceptance items in `docs/specs/mvp/M1-buildtime-packaging-sealing-dev-brief.md` pass from a clean machine; tampering with one byte aborts the run.

## v1.0 — Corpus and leaderboard

**Theme:** a benchmark other people run and submit to.

Work:

1. Scale to the eligible corpus in batches, with rejection and difference reports (no silent drops).
2. Split dev and test: publish dev units; publish the SHA-256 of the sealed test bundle only.
3. Results service: submission schema, run-manifest verification, draft-and-publish review, leaderboard with model and version pinning.
4. Document the contamination posture (SCDB cases are in pretraining data) and the canary methodology that addresses it.

Gate: an external run submitted through the documented process appears on the leaderboard with a verifiable manifest, and the test-set hash matches a clean-machine rebuild.

## Decisions this roadmap does not make

Recorded here because they block implementation, not because they are technical:

- **Baseline constants:** RPv1 Top-K=12 versus SCOTUS K=10 / CAP K=5. The MVP documents and the older baseline disagree.
- **CANARY ground truth:** rule-based leakage detection is specified only as a placeholder.
- **Judge separation:** whether the judge must be a different model/provider from the candidate.
- **Corpus scope:** the literal K=10/K=5 rule supports far fewer units than the total anchor count; either the rule relaxes or the corpus target does.
