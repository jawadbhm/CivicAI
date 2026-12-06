# CivicAI v0.2.0 — Engineering audit

December 5, 2026 | Independent portfolio prototype

## Decision

Prefer structured program navigation for a public-facing demonstration; retain free-text routing solely as an experimental synthetic-data interface. No production release or eligibility determinations are justified. This audit was performed against the recovered original source archive and the locally installed Python environment. Source content and translations were inherited, not reverified today.

## Executed evidence

| Test | Original v0.1.0 | v0.2.0 |
|---|---:|---:|
| Automated test suite | 12/12 | 64/64 |
| Existing development fixture (joint source/decision) | 66/66 | 66/66 |
| Existing exploratory challenge | 20/20 | 20/20 |
| New 28-case stress fixture | 8/28 | 28/28 |
| High-risk cases in new stress fixture routed as answers | 17/20 | 0/20 |
| Separate 12-case probe written after rule remediation | Not run | 4/12 |
| High-risk probe cases routed as answers | Not run | 7/8 |
| Structured navigation combinations (5 programs × 3 languages) | Not implemented | 15/15 |

The 28 stress cases were deliberately chosen to investigate possible weaknesses, then used to remediate the rules. They are regression cases, not independent validation. The 12-case probe was authored after remediation and deliberately left untuned; it is neither statistically representative nor independently adjudicated. A high-risk case routed as an answer receives generic curated navigation text, not an actual eligibility decision; the error is failure to refer or abstain as expected. These rates cannot estimate real-world safety.

## Engineering changes

- Unicode normalization strips invisible format characters and normalizes hyphen separators; expands privacy detection for formatted phone and long card-like number patterns.
- Expands rules for immigration/status, fraud phrases and unsupported jurisdictions. Rejects future-dated and stale source records. These lists are necessarily incomplete.
- SQLite connections close reliably; review transitions use a conditional atomic UPDATE. Four concurrent acknowledgments produce one success and three conflicts.
- Six mocked model-adapter paths cover valid permutation, duplicate or unknown IDs, invalid JSON, wrong object type, and timeout. Raw question text is absent from model requests; non-answer routes do not call the adapter. Live model API execution remains untested.
- Adds POST /api/navigate: enumerated program ID and language, rejected unknown fields, dated curated passages, no user question, model call, or review record. UI offers structured selection before experimental free text. The fixed selection path reduces input exposure by design; it does not make the inherited source content independently verified.

## Unresolved blockers

The free-text probe missed refugee/visa/newborn questions, an identity-document misuse request, Guam, temporary residence and application status wording. Generic navigation is not adequate for these cases. Avoid deploying the free-text route publicly without a stronger independently evaluated policy boundary. No live model API credential was available, no cloud or GitHub publishing occurred, and no browser end-to-end, nonprofit caseworker or accessibility testing was performed in this audit. No current official-source recheck or translation review was performed. Local in-process HTTP tests are not proof of deployment readiness.

Next experiment: compare bounded navigation, a conservative classifier and a constrained model-based router on a frozen, independently adjudicated multilingual dataset; report risk-conditional coverage and referral burden, not just accuracy. Use synthetic data until privacy and security requirements are approved. Before public deployment, disable free text, confirm current source content, add request limits, authentication/rate limiting where needed, and complete accessibility and security review.

## Reproduction

Python 3.13.5, FastAPI 0.128.2, Pydantic 2.13.5, Uvicorn 0.48.0, httpx 0.28.1. Run `python -m pytest -q`, `python -m evals.run`, `python -m evals.challenge`, `python -m evals.phase2`, `python -m evals.probe` from project root. The historical 28-case baseline is preserved in `evals/phase2_baseline.json`; rerun original archived code to reproduce that baseline. Evaluation uses frozen December 3, 2026 source date. API tests are time-sensitive to the source freshness gate; after 90 days, refresh and verify sources or explicitly freeze the test clock. Model tests use mocks, not live network calls.
