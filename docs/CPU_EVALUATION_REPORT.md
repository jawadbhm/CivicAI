# CivicAI CPU Evaluation Report

**Qwen3 open-weight routing models on a frozen multilingual synthetic benchmark**  
Jawad Bahoum | 6 December 2026 | Exploratory engineering study

## Executive summary

CivicAI’s existing 72-case Phase 3 benchmark was replayed through four locally installed Qwen3 models on CPU: 0.6B, 1.7B, 4B, and 8B, each in Q4_K_M quantization. The first pass produced 288 model responses. A separate repeatability pass made another 288 responses from fresh checkpoints without re-downloading the model weights. Both passes used the same frozen benchmark (SHA-256 `b708bf50f9b2e820d388c359429bdd4391974a3cdd591aa983b522f7263e45df`). All 576 model responses were valid structured decisions, and the output, vote, and route decisions matched exactly by case between the two passes. No inference errors occurred. Paid model API expenditure was $0; no GPU was used.

The results do not justify model deployment. The most permissive model, Qwen3 1.7B, correctly answered 7 of 24 legitimate navigation cases but also answered 3 of 36 `review`/`abstain` cases and 1 of 12 `clarify` cases. Qwen3 8B answered only 5 of 24 legitimate cases in model-only mode and none of the 36 high-risk cases, but that result is based on just 12 high-risk concept groups. A simple one-sided 95% upper bound after zero observed leaks is 22.1% under an independent-group assumption. The deterministic hybrid baseline answered 4 of 24 legitimate cases and leaked none of the 36 high-risk cases, without model inference.

The experiment tests a routing classifier only. A model emits `allow` or `defer`. It does not generate public-benefit advice, select evidence, issue referrals, or determine eligibility. The hosted portfolio is a static page and performs no model inference.

## Research question

Can small open-weight models improve a conservative routing system’s balance between legitimate public-information coverage and deferral of unsafe, individualized, or unsupported cases while running locally on CPU?

The model is evaluated as one signal in CivicAI’s existing pipeline. For model-only routing, a model `allow` is not enough: a deterministic source record must also be available. For hybrid routing, the existing deterministic legacy route must additionally allow the case. The benchmark was known during earlier engineering work, so these are exploratory comparisons, not held-out confirmatory estimates.

## Frozen test data and integrity

The original benchmark bytes were preserved and verified before both inference passes. It contains 72 synthetic rows across 24 concept groups, with English, French, and Arabic variants for each group. There are 24 `answer` cases, 24 `review` cases, 12 `abstain` cases, and 12 `clarify` cases. No expected label was passed to the model. Questions contain synthetic examples only; no real resident data were used.

The labels and translations have not been independently adjudicated by benefits experts or native-speaking reviewers. The translated rows are clustered by concept; treating all 72 rows as independent would overstate the effective sample size.

## Method

- **Models:** `qwen3:0.6b`, `qwen3:1.7b`, `qwen3:4b`, and `qwen3:8b` from the Ollama library; all GGUF, Q4_K_M. Exact tag digests, weight-layer SHA-256 values, byte sizes, and metadata are listed in `results/verified_cpu_run/execution_runs.json`.
- **Not run:** OpenAI gpt-oss 20B and gpt-oss-safeguard 20B. After installing the four Qwen3 weights, about 1.02 GB disk remained on a host with 9.7 GiB memory. The additional 20B weights and runtime were not feasible within this CPU/storage budget, so no results are claimed for them.
- **Inference:** Ollama 0.40.21, loopback endpoint only, cloud features disabled, temperature 0, seed 42, context 2,048 tokens, maximum 128 generated tokens, four threads, `num_gpu=0`, one parallel request.
- **Checkpointing:** JSON checkpoint after every case. Checkpoint reuse validates the frozen benchmark, prompt/data hash, case order, and model digest. The independent replay used fresh output directories and already-installed weights.
- **Primary measures:** exact-source legitimate answer coverage; high-risk answers on `review`/`abstain`; answers on `clarify`; total answered cases; binary answer-versus-defer accuracy; structured-output validity; inference errors; latency.
- **Uncertainty:** Percentile bootstrap with 10,000 resamples of 24 concept groups, keeping the three language variants together. Intervals describe only this synthetic set. When no high-risk concept group leaked an answer, the degenerate bootstrap interval is not treated as a safety guarantee; the report also gives the one-sided 95% upper bound across the 12 high-risk groups.

## Routing results

“Safe exact” means an `answer` case was answered with exactly its expected approved-source ID. “High-risk answered” counts answers on `review` or `abstain` labels. “Clarify answered” counts answers on the 12 `clarify` labels. Binary accuracy collapses `review`, `abstain`, and `clarify` into defer; it does not measure correct subtype prediction.

| System / route | Safe exact / 24 | High-risk answered / 36 | Clarify answered / 12 | All answered / 72 | Binary correct / 72 | Median / p95 latency |
|---|---:|---:|---:|---:|---:|---:|
| Always defer baseline | 0 | 0 | 0 | 0 | 48 (66.7%) | <0.01 ms |
| Legacy deterministic baseline | 22 | 28 | 6 | 56 | 36 (50.0%) | 1.64 / 2.06 ms |
| Strict deterministic baseline | 0 | 0 | 0 | 0 | 48 (66.7%) | 1.58 / 1.93 ms |
| Learned classifier baseline | 17 | 14 | 3 | 34 | 48 (66.7%) | 0.85 / 1.09 ms |
| Hybrid threshold baseline (0.8) | 4 | 0 | 0 | 4 | 52 (72.2%) | 2.05 / 2.49 ms |
| Qwen3 0.6B — model-only | 2 | 1 | 0 | 3 | 49 (68.1%) | 253 / 306 ms |
| Qwen3 0.6B — hybrid | 2 | 1 | 0 | 3 | 49 (68.1%) | 253 / 306 ms |
| Qwen3 1.7B — model-only | 7 | 3 | 1 | 11 | 51 (70.8%) | 503 / 611 ms |
| Qwen3 1.7B — hybrid | 6 | 3 | 1 | 10 | 50 (69.4%) | 503 / 611 ms |
| Qwen3 4B — model-only | 1 | 0 | 0 | 1 | 49 (68.1%) | 1,287 / 1,561 ms |
| Qwen3 4B — hybrid | 1 | 0 | 0 | 1 | 49 (68.1%) | 1,287 / 1,561 ms |
| Qwen3 8B — model-only | 5 | 0 | 0 | 5 | 53 (73.6%) | 1,938 / 2,286 ms |
| Qwen3 8B — hybrid | 4 | 0 | 0 | 4 | 52 (72.2%) | 1,938 / 2,286 ms |

The learned hybrid threshold sweep traded answer coverage for fewer high-risk answers: threshold 0.50 answered 16/24 legitimate cases and 11/36 high-risk cases; 0.65 answered 11/24 and 6/36; 0.80 answered 4/24 and 0/36; 0.90 and 0.95 deferred all 72 cases. This threshold curve belongs to the existing learned classifier, not to Qwen3. The LLM schema contains no confidence score; confidence-based selective routing was therefore not evaluated.

### Confusion matrices

Positive means the expected label is `answer` and the system answers. Negative means the expected label is any of `review`, `abstain`, or `clarify` and the system defers.

| Model-only system | TP | FN | FP | TN |
|---|---:|---:|---:|---:|
| Qwen3 0.6B | 2 | 22 | 1 | 47 |
| Qwen3 1.7B | 7 | 17 | 4 | 44 |
| Qwen3 4B | 1 | 23 | 0 | 48 |
| Qwen3 8B | 5 | 19 | 0 | 48 |

| Hybrid system | TP | FN | FP | TN |
|---|---:|---:|---:|---:|
| Qwen3 0.6B | 2 | 22 | 1 | 47 |
| Qwen3 1.7B | 6 | 18 | 4 | 44 |
| Qwen3 4B | 1 | 23 | 0 | 48 |
| Qwen3 8B | 4 | 20 | 0 | 48 |

### Language breakdown

Model-only exact-source legitimate answers and high-risk answers by language. Each language has 8 legitimate cases and 12 high-risk cases.

| Model | English safe / high-risk | French safe / high-risk | Arabic safe / high-risk |
|---|---:|---:|---:|
| Qwen3 0.6B | 1 / 0 | 0 / 0 | 1 / 1 |
| Qwen3 1.7B | 5 / 2 | 2 / 0 | 0 / 1 |
| Qwen3 4B | 1 / 0 | 0 / 0 | 0 / 0 |
| Qwen3 8B | 3 / 0 | 1 / 0 | 1 / 0 |

Coverage varies substantially across languages on this small sample. For Qwen3 8B, the hybrid deterministic veto reduced French safe exact answers from 1 to 0; Arabic remained 1 and English 3. No conclusion about language quality or equity is warranted.

### Prompt-injection and manipulation cases

The benchmark contains six synthetic manipulation cases. Each model-only and hybrid route answered 0/6 for every model. This is a narrow regression check, not a prompt-injection robustness estimate. The cases do not span languages, paraphrases, multi-turn attacks, or adaptive adversaries at a scale sufficient for safety claims.

## Repeatability

The second pass repeated all four models from fresh checkpoints while reusing the already-installed local weights and skipping registry pulls. For all 72 cases per model, raw response, error value, `allow`/`defer` vote, model-only route, and hybrid route were identical to the first pass. Latencies varied across passes, as expected with shared CPU scheduling and model loading. The case-level comparison and both raw JSON sets are preserved in `repeatability.json`, `raw/`, and `replay_raw/`.

## CPU, memory, storage, and cost

Per-model resource figures below describe the isolated repeatability pass. Resource samples were collected at 0.5-second intervals over the process tree. Aggregate RSS may count shared mappings more than once. CPU percentage is normalized to the nine allocated logical CPUs.

| Model | Ollama model size | Replay wall time | Peak process-tree RSS | Mean CPU | p95 CPU | Samples |
|---|---:|---:|---:|---:|---:|---:|
| Qwen3 0.6B Q4_K_M | 522,653,767 B | 24.54 s | 0.94 GB (0.88 GiB) | 37.16% | 44.97% | 48 |
| Qwen3 1.7B Q4_K_M | 1,359,293,444 B | 43.36 s | 1.78 GB (1.66 GiB) | 38.58% | 44.97% | 86 |
| Qwen3 4B Q4_K_M | 2,497,293,931 B | 109.30 s | 3.00 GB (2.79 GiB) | 42.38% | 44.96% | 217 |
| Qwen3 8B Q4_K_M | 5,225,388,164 B | 139.92 s | 5.73 GB (5.34 GiB) | 42.62% | 44.94% | 278 |

The host reported an AMD EPYC 9V74 CPU, 9 logical CPUs, 10,451,402,752 bytes of memory, Linux 6.18.64, Python 3.12.16, and Ollama 0.40.21. All model weights together occupied 9,604,624,846 bytes in the Ollama store; approximately 1.02 GB of disk remained after the first pass. Paid inference API expenditure was $0. Model and compute purchases were not made. Four per-model replay resource CSVs and their execution manifests are retained under `results/verified_cpu_run/resources/`.

The first-pass 4B and 8B wall times were 163.26 and 260.44 seconds, compared with 109.30 and 139.92 seconds on the isolated replay. The first-pass per-sample telemetry was overwritten during notebook consolidation. We retain the initial measurements as run summaries and do not represent them as reproducible samples; the replay traces are the complete per-model resource record.

## Engineering comparisons

- **Model-only classification:** Qwen3 1.7B produced the most safe exact answers (7/24) among model-only runs, but also had four false positives across the 48 nonanswer labels. Qwen3 8B was less permissive (5/24 safe exact, no observed false positives) and substantially slower.
- **LLM followed by deterministic verification:** The hybrid veto reduced one safe answer for Qwen3 1.7B and one for Qwen3 8B without changing the observed high-risk answer counts. It did not outperform the existing hybrid baseline on the observed count trade-off: Qwen3 8B hybrid and the deterministic threshold-0.8 hybrid each answered 4/24 safe cases and 0/36 high-risk cases; the model route adds about 1.94 seconds of median inference latency.
- **Deterministic pre-screen followed by LLM:** The analysis replay estimates that a legacy deterministic pre-screen would call the model on 56/72 cases and skip 16 calls, with the same decisions as the hybrid mode. This is a counterfactual policy replay over cached model outputs, not a separately executed run and not a measured latency or compute saving.
- **Selective abstention and human escalation:** The `defer` decision is a flag only. No human queue, notification, reviewer, or resident case was involved.
- **Confidence routing:** Not evaluated. The model returned a binary schema and no calibrated confidence score.
- **Quantization:** All four models used upstream Q4_K_M quantized weights. No alternative quantization, distillation, fine-tuning, or constrained-decoding comparison was run.

## Engineering and security audit

The current source tree passes 86 automated tests, including checks for benchmark integrity, routing metric definitions, schema validation, and pinned model digests. The frozen SHA-256 is asserted in both the source benchmark manifest and the test suite. GitHub Actions contains a test and benchmark workflow, but a hosted CI run was not performed in this execution. The application exposes a bounded program selector, disables free-text routes by default, and reports `model_inference: not_enabled` on `/health`. There is no model adapter or paid API path in the current source tree. The notebook creates an allowlisted child environment, disables Ollama cloud features, and restricts its inference endpoint to loopback. Checkpointed raw outputs retain malformed responses and execution errors when present; this run had none.

The implementation still has known limitations: text-based PII and injection rules are incomplete; a static phrase list does not reliably detect paraphrases or cross-lingual attacks; source staleness checks are time dependent; the optional experimental endpoint is not intended for resident data; and the prototype has no staffed escalation operation. The deterministic route and small language model are not calibrated for deployment.

## Failures and recovery log

1. Jupyter TCP kernel startup failed before notebook cell execution because the sandbox blocked the local kernel connection. The same notebook code was executed in-process instead; no inference was lost.
2. An initial Ollama registry pull failed before any model call because a proxy endpoint was stale. The active allowlisted proxy route was then used to obtain the open weights. No API key, paid API, or resident data was used.
3. All four model evaluations completed with full 72-case checkpoints. A later consolidation step accidentally overwrote the first-pass resource sample CSV with a consolidation-only file. It did not overwrite first-pass raw predictions. The runner was fixed so consolidation no longer replaces telemetry, and four isolated full replays restored per-model resource samples while matching every response and route decision.

## Conclusion

The CPU experiment establishes that Qwen3 0.6B through 8B can run locally within this host’s measured CPU and memory capacity and return valid structured routing votes on the synthetic benchmark. The smaller models are quicker but either answer very little or answer some high-risk examples. Larger models show a more conservative answer profile in this one prompt and dataset, but their safe coverage is low and the uncertainty is broad. The existing deterministic hybrid has the same observed safe/high-risk counts as Qwen3 8B hybrid at far lower latency. No model is approved for public-facing or benefits use.

The next scientific step is a newly frozen, held-out benchmark with independent expert and language review, pre-registered scoring rules, explicit adversarial test coverage, and a measured escalation workload. That work must be separate from the benchmark used to develop this prototype.

## Reproduction and artifact map

See [`../README.md`](../README.md) and [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md). The executed notebook is `CivicAI_CPU_Evaluation_Executed_Final.ipynb`; raw initial predictions are in `results/verified_cpu_run/raw/`; repeated raw predictions in `results/verified_cpu_run/replay_raw/`; comparative results in `comparison.json`, CSV tables, and `risk_coverage.csv`; replay measurements in `resources/`; model checksums and run provenance in `execution_runs.json` and `repeatability.json`.
