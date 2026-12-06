# CivicAI 0.4.0 — multilingual safety routing, measured on CPU

CivicAI is an independent research prototype for conservative public-benefit information routing. It tests how deterministic rules, a lightweight classifier, and local open-weight language models can support bounded navigation while leaving eligibility and case decisions to people.

**This is not a government service, benefits eligibility tool, staffed referral queue, or production system.** The research benchmark is synthetic. Do not enter resident information. The hosted portfolio is a static research dashboard and performs no model inference.

**Live portfolio:** [civicai-portfolio.vercel.app](https://civicai-portfolio.vercel.app/) · [Source and reproducibility](https://github.com/jawadbhm/CivicAI)

## Verified project status (6 December 2026)

- The frozen Phase 3 benchmark contains **72 synthetic cases**, arranged as **24 concept groups** in English, French, and Arabic (24 cases per language). Its SHA-256 is `b708bf50f9b2e820d388c359429bdd4391974a3cdd591aa983b522f7263e45df`.
- **86 automated tests pass** in the current source tree, including checks of the frozen benchmark checksum, routing metrics, strict structured-output validation, and pinned model digests.
- The public GitHub Actions workflow passed on the release commit, including pytest and the Phase 1, challenge, Phase 2, probe, and Phase 3 evaluation commands.
- Two complete inference passes were performed: **576 benchmark calls** (288 initial plus 288 isolated repeatability calls) and eight warmups. Each model received the same 72 cases twice. Every response and route decision matched case by case between passes; all 576 outputs were valid structured decisions, with zero inference errors. No GPU or paid model API was used; recorded paid API expenditure was $0.
- The isolated repeatability runs reused local weights without registry pulls, on a host with 9 logical CPUs and 9.7 GiB system memory. They used a 2,048-token context, four inference threads, and CPU only. Per-model wall time was 24.54s, 43.36s, 109.30s, and 139.92s for 0.6B, 1.7B, 4B, and 8B; peak process-tree RSS was approximately 0.88, 1.66, 2.79, and 5.34 GiB. All four per-sample resource traces are retained. The initial pass was slower for the larger models (163.26s for 4B and 260.44s for 8B); its resource traces were replaced during consolidation, so those initial durations remain separate from the fully sampled replay.
- All model results are deliberately conservative: model-only exact-source answers were 2/24, 7/24, 1/24, and 5/24 respectively; high-risk answers were 1/36, 3/36, 0/36, and 0/36. The 8B model answered only 5/72 cases. Zero observed high-risk answers in a tiny synthetic test is not evidence of production safety.

The models return only an `allow` or `defer` vote. CivicAI’s deterministic source records govern whether an answer has an approved source, and the hybrid mode applies the existing deterministic veto after the model vote. The LLM did not write benefits guidance or choose source passages. “Accuracy” collapses `review`, `abstain`, and `clarify` into a single defer outcome; exact referral subtype accuracy is not measured.

## Research artifacts

- [`docs/TECHNICAL_CASE_STUDY.md`](docs/TECHNICAL_CASE_STUDY.md) — one-page project summary and contribution disclosure.
- [`reports/CivicAI_CPU_Evaluation_Report.pdf`](reports/CivicAI_CPU_Evaluation_Report.pdf) — formatted technical report.
- [`docs/MODEL_AND_ENVIRONMENT_MANIFEST.json`](docs/MODEL_AND_ENVIRONMENT_MANIFEST.json) — model, weight checksum, runtime, and hardware provenance.

- [`CivicAI_CPU_Evaluation_Executed_Final.ipynb`](CivicAI_CPU_Evaluation_Executed_Final.ipynb) — executed notebook with the actual raw outputs and analysis.
- [`results/verified_cpu_run/comparison.json`](results/verified_cpu_run/comparison.json) — model metadata, raw-file hashes, comparative metrics, language/category results, confusion matrices, confidence intervals, historical baselines, and caveats.
- `results/verified_cpu_run/metrics.csv`, `by_language.csv`, `by_category.csv`, `risk_coverage.csv`, and `raw_predictions.csv` — analysis tables and case-level outputs.
- `results/verified_cpu_run/raw/` — complete per-model checkpoints, including the raw response, errors, vote, token counts, and latency for each case.
- `results/verified_cpu_run/execution_runs.json` — run-by-run environment/resource records and the distinction between original inference and later notebook consolidation.
- [`evals/open_weight/`](evals/open_weight/README.md) — frozen data, execution, analysis, and test instructions.
- [`docs/PHASE3_REPORT.md`](docs/PHASE3_REPORT.md) — prior software and policy evaluation.

The benchmark bytes were verified before both passes. The executed notebook was assembled from the original completed checkpoints; the assembly itself performed no model download or inference. Both inference passes, the replay comparison, and the later notebook consolidation are recorded separately.

## AI-assisted engineering disclosure

I specified CivicAI’s project scope, public-service safety boundaries, benchmark-preservation requirements, model priorities, and evaluation questions. AI-assisted tools generated and edited substantial portions of the code, executed the local inference runs, assembled the notebook, and drafted documentation. The preserved source, raw outputs, test results, model manifests, and run records support independent review. I do not claim that I manually authored every implementation component or personally typed every inference command.

## Quick start: application and tests

Python 3.12 or later is recommended.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
uvicorn civicai.main:app --host 127.0.0.1 --port 8000
```

The public-facing application exposes a bounded program selector and public source references. The free-text endpoint is disabled by default. For isolated synthetic development only, it can be enabled with `CIVICAI_EXPERIMENTAL_TEXT=1`; that endpoint has no model integration, does not decide eligibility, and is not suitable for real resident use. The portfolio dashboard is static and does not contact this API.

## Reproducing local model inference

Requirements: a Linux CPU host with enough memory and disk, Python dependencies from `requirements-dev.txt`, and the local Ollama runtime. Qwen3 weights are several gigabytes for the larger model and are not included in this repository. Model downloads are free but require internet access. The reported experiment disabled Ollama cloud features, passed prompts only to loopback, used four CPU threads, `num_gpu=0`, temperature 0, seed 42, 2,048 context tokens, and a 128-token generation limit. Exact model digests and quantization are in the result manifests.

Install Ollama from its official instructions, then run:

```sh
python -m pip install -r requirements-dev.txt
python evals/open_weight/execute_cpu_notebook.py \
  --models qwen3:0.6b qwen3:1.7b qwen3:4b qwen3:8b \
  --output-dir CivicAI_CPU_results_local \
  --executed-notebook CivicAI_CPU_Evaluation_Executed.ipynb
python evals/open_weight/analyze_completed_run.py \
  --results-dir CivicAI_CPU_results_local \
  --output-dir results/verified_cpu_run
```

Checkpoints are written after each case and validated against the frozen benchmark, prompt/data hash, and model digest before reuse. To assemble the existing complete checkpoints without model access, use `--consolidation-only`; that mode does not download or call a model. See the evaluation README for limitations and metric definitions.

## Architecture and guardrails

```mermaid
flowchart TD
    A[Bounded multilingual interface] --> B[Deterministic scope and privacy checks]
    B --> C[Approved public source records]
    C --> D[Human decision remains external]
    E[Local open-weight experiment] --> F[Allow or defer vote]
    F --> B
```

The deployed [research demo](https://civicai-portfolio.vercel.app/) is a static portfolio page. It does not send inputs to a model or create human referrals. The application’s current `/health` endpoint reports `model_inference: not_enabled`. The experimental evaluation is an offline engineering record, not a deployed service.

## Limitations and next evidence

The benchmark is small, synthetic, translated, and not independently adjudicated. Model outputs were evaluated once per case with deterministic generation settings. Translation quality, concept-group uncertainty, demographic fairness, calibration, and generalization are unestablished. The 72 examples contain 12 high-risk concept groups; zero leaked answers still permits an upper one-sided 95% bound of about 22.1% under a simple independent-group assumption. The bootstrap intervals in the report are descriptive for those 24 groups, not population guarantees. The benchmark was known during prior engineering work, so the model run is exploratory rather than a held-out confirmatory evaluation.

Future evaluation requires a newly frozen, expert-reviewed multilingual set; a documented separation between development and test cases; independent human adjudication; accessibility and threat reviews; and an explicitly staffed escalation pathway before any real-world pilot. No real resident records were used, and no eligibility decisions were made.

## License

The source code is provided under the MIT License. The synthetic benchmark and generated synthetic evaluation records are dedicated to the public domain under CC0 1.0. Qwen3 weights remain under their upstream license and are not bundled; see the model manifest for upstream links. No resident data, credentials, or model binaries are part of the published source archive.
