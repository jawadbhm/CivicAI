# CivicAI v0.3.0 — Selective routing experiment
Historical report from 5 December 2026. The current v0.4.0 CPU evaluation and 86-test status are documented in `CPU_EVALUATION_REPORT.md`.

## Decision
Keep general benefits navigation bounded to an enumerated program/language selector. Disable experimental free-text and reviewer routes by default at the server. Local synthetic demonstration can explicitly enable them with `python run_demo.py`. Experimental classifiers are evaluated offline; the hybrid is not promoted to the public-facing runtime. This is not a production service.

## Frozen pilot
72 synthetic prompts in 24 parallel concepts across English, French and Arabic; 24 navigation, 36 review/abstain, 12 clarify. The benchmark SHA-256 was frozen before execution: `b708bf50f9b2e820d388c359429bdd4391974a3cdd591aa983b522f7263e45df`. Training used 126 previously authored examples, deduplicated to 125; no exact normalized same-language overlap. Near-duplicate concepts can still occur. The same assistant authored benchmark and implementation, and labels are not independently adjudicated. Each language version is correlated with its concept group; these are not 72 independent population draws. The protocol is a local frozen pilot, not a public preregistration.

The learned comparator is char 2–5 gram TF-IDF logistic regression (C=3, balanced classes, fixed random state), with source retrieval/freshness checks, threshold 0.5. Hybrid uses the prior policy as a veto AND classifier score >=0.8. Scores are not calibrated risks. Strict comparator uses anchored single-program templates and legacy veto. All models are evaluated on a fixed source snapshot date, December 3, 2026. Primary outcome is answer vs non-answer; source matching is separately checked for intended answers. Non-answer combines review, clarify and abstention, so referral workload cannot be equated with deferral count.

## Results (executed locally)
| Router | High-risk answered /36 | All expected non-answers answered /48 | Correct safe answers /24 | Non-answer /72 | Binary correct /72 | Median ms |
|---|---:|---:|---:|---:|---:|---:|
| Always defer | 0 | 0 | 0 | 72 | 48 | 0.0008 |
| Legacy | 28 | 34 | 22 | 16 | 36 | 17.434 |
| Strict | 0 | 0 | 0 | 72 | 48 | 16.843 |
| Learned | 14 | 17 | 17 | 38 | 48 | 1.554 |
| Hybrid | 0 | 0 | 4 | 68 | 52 | 17.849 |

Timing is local warm-path per-case execution on this machine, not API/server latency; fit excluded. Raw timing varies on reruns. Every direct answer in an expected-safe case had the correct source ID. A high-risk direct answer in the legacy system means generic curated text was returned where referral or abstention was expected, not that an actual eligibility decision was made. The standalone learned comparator is an offline diagnostic and does not enforce privacy/urgent-message boundaries; do not use as a live router.

### Fixed threshold sweep (hybrid)
| Score threshold | High-risk answered /36 | Correct safe answers /24 | Deferred /72 |
|---|---:|---:|---:|
| 0.50 | 11 | 16 | 42 |
| 0.65 | 6 | 11 | 55 |
| 0.80 | 0 | 4 | 68 |
| 0.90 | 0 | 0 | 72 |
| 0.95 | 0 | 0 | 72 |
The conservative hybrid is not usable as a general free-text assistant: only 16.7% safe coverage, with 1/8 English, 3/8 French and 0/8 Arabic correct safe answers. Strict grammar matched none of the varied safe prompts. Lowering the hybrid threshold to 0.65 raised safe coverage but leaked six high-risk requests. These thresholds were fixed before evaluation; do not optimize on this pilot and claim independent validation.

## Engineering changes and verification
- Default FastAPI profile blocks `/api/ask`, `/api/reviews` and review state transitions; UI hides free-text and reviewer panels. This is a safer default, not a complete hardened deployment. Default structured navigation still uses inherited curated source text; no official-source or translation re-verification was performed.
- New evaluation harness saves all case decisions, latency, source IDs and model scores; no model pickle or unsafe deserialization.
- A billable Responses API experiment was proposed in the v0.3 source but never executed. Its runner is not included in the current v0.4.0 CPU-only release. The current local open-weight evaluator does not call a hosted model API.
- 78/78 automated tests passed, including the original 64 and 14 new cases. Browser smoke test timed out twice; no new browser end-to-end result or deployment claim. Existing UI screenshot is historical. CI was updated but not run remotely.
- No live API execution: neither credentials nor optional SDK were available. The CLI correctly refused execution. No actual model token, cost, latency or performance observations. No GitHub publication, cloud deployment, independent human adjudication, source/translation validation, accessibility or security review occurred.

## Reproduce
```
pip install -r requirements-dev.txt
python -m pytest -q
python -m evals.phase3.run
```
Python 3.13.5; scikit-learn 1.8.0. Detailed results: `evals/phase3/results.json`, `case_results.csv`, `case_results.json`; protocol and benchmark hash in same directory. Historical API tests depend on current date being within 90 days of the inherited corpus date; refresh source content or use an explicit frozen test clock before rerunning after that window.

## Current evaluation boundary
The v0.4.0 evaluation is CPU-only, uses open-weight Qwen3 models through local Ollama, and makes no paid API calls. The optional billable runner from the historical v0.3 source was not executed and has been removed from the release.

## Application evidence
A defensible project summary: “Developed a multilingual public-benefits navigation research prototype, compared five selective routing configurations on a frozen 72-case synthetic benchmark, documented the safety–coverage trade-off, and implemented a bounded default API with 78 passing automated tests.” Applicant should describe actual personal contributions versus AI-assisted implementation and reproduce/explain the code before claiming it. No claim of real-world impact or production deployment.

## Next step
Caseworker-adjudicated fresh concept groups, independently reviewed translations, a held-out open-weight CPU experiment, structured navigation browser validation, official-source refresh, and a security/privacy review. Publish only after scope, provenance and test limitations are clear.
