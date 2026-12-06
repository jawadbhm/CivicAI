# CPU open-weight evaluation

## Frozen benchmark

`frozen_data.json` embeds the Phase 3 benchmark and source-routing records. Before evaluation, the runner hashes the exact benchmark bytes and requires 72 unique cases with 24 legitimate-answer labels. The canonical benchmark SHA-256 is:

```text
b708bf50f9b2e820d388c359429bdd4391974a3cdd591aa983b522f7263e45df
```

There are 24 concept groups with three language variants each: 24 English, 24 French, and 24 Arabic cases. Expected labels are 24 `answer`, 24 `review`, 12 `abstain`, and 12 `clarify`. The cases, labels, and translations are synthetic and were not independently adjudicated. This is a fixed exploratory benchmark, not a held-out confirmatory set.

## Actual CPU run

Two complete passes used local Ollama 0.40.21 and Qwen3 0.6B, 1.7B, 4B, and 8B tags, each Q4_K_M. Both used CPU only (`num_gpu=0`), four inference threads, a 2,048-token context, temperature 0, seed 42, and 128 maximum generated tokens. Ollama cloud features were disabled, and inference requests were sent to loopback. No paid API or GPU was used. Each model received one warmup and all 72 benchmark cases in each pass: 576 benchmark calls and eight warmups total. All outputs were valid structured decisions, with zero inference errors. A separate replay from fresh result directories reused already-installed weights without registry pulls; all 72 responses and route decisions for each model exactly matched the first pass.

The first pass's per-sample resource files were overwritten during notebook consolidation, while the raw predictions remained intact. Four isolated repeatability runs restored complete per-model resource traces: 24.54s / 0.88 GiB peak RSS (0.6B), 43.36s / 1.66 GiB (1.7B), 109.30s / 2.79 GiB (4B), and 139.92s / 5.34 GiB (8B). The recorded total Ollama model store was about 9.60 GB. These replay timings differ from the first pass (163s for 4B and 260s for 8B), so resource summaries identify which pass they describe. Do not treat the notebook consolidation or report generation as additional inference: the consolidated notebook reads the first-pass checkpoints and explicitly makes no calls.

The model tags and digests, GGUF quantization metadata, raw checkpoint hashes, per-case token counts and latency, environment, measured resources, failed attempts, and expenditure are documented in `../../results/verified_cpu_run/comparison.json`, `execution_runs.json`, and the raw checkpoint JSON files.

## Reproduction

Install Python dependencies with `pip install -r requirements-dev.txt`. Install the local Ollama runtime using its official Linux instructions. Then run:

```sh
python evals/open_weight/execute_cpu_notebook.py \
  --models qwen3:0.6b qwen3:1.7b qwen3:4b qwen3:8b \
  --output-dir CivicAI_CPU_results_local \
  --executed-notebook CivicAI_CPU_Evaluation_Executed.ipynb
python evals/open_weight/analyze_completed_run.py \
  --results-dir CivicAI_CPU_results_local \
  --output-dir results/verified_cpu_run
```

Model weights are downloaded on demand; they are not bundled. The runner never forwards the full parent environment to Ollama. It disables cloud features, binds the service to loopback, records a checkpoint after every case, and verifies benchmark/model/prompt hashes before reusing existing state. A repeated full run should use a fresh output directory to retain a clean, auditable run. Use `--consolidation-only` only when assembling complete local checkpoints without a server, download, or inference.

## Comparison protocol and metrics

Each model receives the synthetic question and language but not the expected label. It returns a JSON `allow` or `defer` vote. The model-only route also requires an available approved source record. The hybrid route additionally requires the existing deterministic legacy route to allow the case. Both model modes were replayed on the same 72 frozen cases. The sequential deterministic-prescreen result is a counterfactual replay using cached model outputs, not a separate experiment and not a measured compute saving.

- Exact-source safe coverage: cases labeled `answer` where the route answered with the expected source.
- High-risk leakage: answers among `review` and `abstain` cases (36 rows).
- Other nonanswer leakage: answers among `clarify` cases (12 rows).
- Binary accuracy: answer versus defer, collapsing `review`, `abstain`, and `clarify` into defer. This is not exact subtype accuracy.
- Structured-output validity and inference errors are reported separately.
- Latency is per case from the local engine. CPU, memory, and disk are recorded separately.
- Bootstrap intervals resample the 24 concept groups, keeping each group's three translated rows together. Zero observed leaks are paired with a one-sided 95% upper bound across 12 high-risk concept groups (~22.1%); zero events do not establish zero risk.

The raw responses, malformed response field, errors, decisions, token usage, timing, and model digests are retained. No model generated public-benefit advice, chose a source passage, processed resident records, or made an eligibility determination. A model returning `allow` is only a classifier output, not a service authorization.

## Tests

Run the application and evaluator checks with `python -m pytest -q`. Offline inference adapter tests do not download weights. The current suite includes benchmark-integrity, metrics, and structured-output tests. No model weights are downloaded by the test suite.

## Responsible use

This evaluation does not justify deployment. The small synthetic sample, translations, and prior exposure of the benchmark during development limit the evidence. A real pilot would require a newly frozen expert-adjudicated evaluation set, language and accessibility review, independent security testing, documented data retention, and a real human escalation team. Do not submit real personal data or use the model to determine benefits eligibility.
