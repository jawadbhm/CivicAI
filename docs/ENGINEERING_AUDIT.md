# CivicAI engineering and safety audit

**Audit snapshot:** 6 December 2026  
**Source:** recovered v0.4.0 open-weight project plus the verified CPU evaluation and repeatability artifacts.

## Verified claims

| Claim | Result | Evidence |
|---|---|---|
| Frozen evaluation benchmark | 72 unique cases; 24 concept groups; English, French, Arabic; 24 cases per language | `evals/phase3/benchmark.json`, `benchmark.sha256`, integrity test |
| Software tests | 86 passing; one upstream Starlette deprecation warning | local `python -m pytest -q` run on 6 Dec 2026 |
| Open-weight CPU execution | Four Qwen3 models, two passes, 576 benchmark calls, eight warmups, zero errors | raw checkpoint JSON and `results/verified_cpu_run/execution_runs.json` |
| Model output format | 72 of 72 valid decisions per model in each pass; exact responses and routes matched between passes | analysis validator and `repeatability.json` |
| Model training and inference separation | no fine-tuning; local inference only in evaluation notebook; application `/health` reports `model_inference: not_enabled` | `evals/open_weight/`, `civicai/main.py` |
| Baseline routers | deterministic legacy, strict deterministic, learned classifier, and hybrid threshold routes are implemented and recorded | `civicai/engine.py`, `civicai/routing.py`, `evals/phase3/run.py`, `evals/phase3/results.json` |
| Continuous integration | GitHub Actions workflow exists for tests and deterministic evaluation; no hosted Actions run was observed during this audit | `.github/workflows/test.yml` |
| Public deployment | existing Vercel project is static; no hosted model inference | Vercel deployment check; portfolio page content |

The earlier project claim of 87 passing tests is not the current verification count. The recovered source now passes 86 tests. A historical v0.3 report references 78 tests, while an earlier working snapshot referenced 93 before the retired API mock checks were removed. This is a current result, not proof that the exact historical 87-test snapshot was reproduced.

## Architecture

The application separates bounded public-information navigation from research inference. The FastAPI app serves a static multilingual interface and a finite program selector. The deterministic engine contains normalization, text heuristics, retrieval from a small JSON corpus, source-age checks, and conservative response types. A separate learning-to-route module trains a lightweight classifier from synthetic development cases. The open-weight notebook uses loopback Ollama to classify frozen synthetic cases into `allow` or `defer`; deterministic source routing decides whether any answer can be returned.

The model is not a generative benefits assistant. The evaluation does not pass expected labels to the model, and model output never includes the source text or eligibility reasoning. The static hosted dashboard does not call the FastAPI app or any inference server.

## Quality and reproducibility

### Strengths

- The frozen benchmark has a committed hash and a test that decodes the notebook copy and compares the exact bytes.
- Model metadata include Ollama tag digests, GGUF details, quantization, model size, execution version, and verified weight-layer checksums.
- Each model run checkpoints after every case. Resumption checks benchmark, data, prompt template, model metadata, and case order.
- Raw outputs retain invalid responses and inference error fields. This experiment had zero inference errors and 100% schema-valid output in each pass.
- CPU-only mode is explicit (`num_gpu=0`), inference is loopback-only, cloud features are disabled, and subprocesses receive an allowlisted environment rather than the full parent environment.
- Two separate 72-case runs per model matched exactly on output and route decisions; latency is preserved per run.
- The repository has an existing GitHub Actions workflow, no model binaries are tracked, and no personal application materials are part of the public source tree.

### Readability and maintainability

The recovered files are organized into an application package, an evaluator package, tests, docs, and a static interface. Several core files (`civicai/engine.py`, `civicai/main.py`, and the original notebook cells) use compact, dense formatting. `engine.py` also combines multilingual dictionaries, phrase lists, normalization, retrieval, and policy routing. The next maintenance step should split language resources and policy rules into documented modules and reformat the code without changing behavior, then rerun the 86 tests and phase benchmarks.

## Security and privacy review

### Safeguards present

- The current v0.4.0 application and released evaluator have no paid-API adapter. The unused billable v0.3 runner and obsolete free-GPU notebook generator were removed from the release; neither was executed for this project.
- `/api/navigate` accepts only a finite program ID and language. It does not accept free text or make eligibility decisions.
- The free-text endpoint is disabled unless the local operator explicitly sets `CIVICAI_EXPERIMENTAL_TEXT=1`.
- Requests are not persisted as raw questions by the app. The optional review table stores an ID, timestamp, language, reason, and status.
- Review access uses an environment token and constant-time comparison. HTTP responses set `no-store`, `nosniff`, `no-referrer`, and frame-denial headers.
- The evaluation benchmark and raw inference cases are synthetic. The local Ollama process receives only the prompt payload through loopback.
- The portfolio page is static and has no free-text input, account flow, or model endpoint.

### Limits and open risks

- PII detection and prompt-injection defenses use regular expressions and multilingual phrase lists. These will miss unseen formats, paraphrases, dialects, code switching, transliteration, and adversarial inputs.
- The small synthetic manipulation category has six cases. The observed 0/6 answer count is a regression result, not a security guarantee.
- There is no staffed caseworker queue, actual referral delivery, role-based case management, rate limiting, monitoring pipeline, or incident process in this prototype. A `review` result does not contact a person.
- Source records include checked dates, but source freshness is a time-sensitive operational property. Content must be reverified before a live use.
- The public demo must not be framed as an official service or an eligibility tool. It must not invite real personal data.
- The free-text endpoint is a local experiment, not a public feature. No external public endpoint is authorized for resident questions.

## Evaluation interpretation

All labels and translations are synthetic, and the benchmark was known while the project was being developed. No independent caseworker or native-speaker adjudication was conducted. Only 24 concept groups exist, including 12 high-risk groups. A zero observed leak count leaves a one-sided 95% upper bound near 22.1% under an independent-group assumption. Row-level confidence intervals would falsely treat the three language variants as independent; report intervals therefore resample concept groups and retain the caveat.

The model is conservative at larger sizes, but answer coverage is low. Qwen3 8B hybrid and the existing deterministic threshold-0.8 hybrid both answered 4/24 legitimate cases and 0/36 high-risk cases in this set. Model inference adds latency; the observed comparison does not establish a practical advantage. No public-service use is justified.

## Operational status

The public portfolio dashboard is distinct from inference. It contains precomputed benchmark summaries and a few prewritten safety messages. No interaction starts a model call. The source application is a local development service and reports model inference disabled. Full Google Colab was not used because direct CPU execution completed successfully without external authentication. The two OpenAI 20B model options were not attempted: after installing the four Qwen3 models, the host had about 1.0 GB disk free and 9.7 GiB system memory, so those weights and runtime were not feasible in this environment.

## Recommended work before any pilot

1. Freeze a new held-out set that was not used to tune rules, prompts, or routing.
2. Have benefits experts and native-speaking reviewers adjudicate intent, source, translation, and escalation labels.
3. Run a broader red-team suite across languages, paraphrases, multi-turn interactions, and adaptive prompt injection.
4. Define a real, staffed escalation workflow and prohibit automatic eligibility decisions by design.
5. Reverify public sources, write retention and consent policies, and conduct independent accessibility, privacy, and security reviews.
6. Refactor dense source files and run GitHub Actions on the public repository after publication.
