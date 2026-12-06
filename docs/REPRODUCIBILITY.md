# Reproducing the CivicAI CPU evaluation

This document describes the local CPU experiment completed on 6 December 2026. It uses only synthetic cases and open-weight model tags. It does not use Colab, GPUs, paid APIs, credentials, or real resident data.

## Frozen inputs

- Benchmark: `evals/phase3/benchmark.json`
- Benchmark SHA-256: `b708bf50f9b2e820d388c359429bdd4391974a3cdd591aa983b522f7263e45df`
- Cases: 72; 24 concept groups; 24 each English, French, Arabic
- Frozen source/routing data: `evals/open_weight/frozen_data.json`
- Required model-tag digests are pinned in `evals/open_weight/runner.py` and `CivicAI_CPU_Evaluation.ipynb`. If a public tag moves, the evaluator stops with a digest mismatch. Do not silently accept a different model revision.

## Runtime record

The measured host had an AMD EPYC 9V74 CPU, 9 logical CPUs, 10,451,402,752 bytes of system memory, Linux 6.18.64, Python 3.12.16, and Ollama 0.40.21. The exact Python package versions installed in the evaluation environment are recorded in `reproducibility/python_3.12.16_freeze.txt`; the separate Ollama runtime version is recorded here and in the model manifest. All model requests used Q4_K_M GGUF weights, four threads, `num_gpu=0`, a 2,048-token context, temperature 0, seed 42, and a 128-token output limit. Ollama cloud mode was disabled and inference was sent to `127.0.0.1`. Exact tag digests, layer checksums, model sizes, and run-by-run resource records are in `results/verified_cpu_run/execution_runs.json`.

## Fresh run

Create and activate an environment, install the project dependencies and evaluator requirements, and install Ollama from its official instructions. The model pulls are public and free but require internet access. The four model weights together require about 9.6 GB of disk in this measured setup; the large tags approach the host’s memory and storage limits.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

For a single output directory and one combined run:

```sh
python evals/open_weight/execute_cpu_notebook.py \
  --models qwen3:0.6b qwen3:1.7b qwen3:4b qwen3:8b \
  --output-dir results/local/combined \
  --executed-notebook results/local/combined/CivicAI_CPU_Evaluation_Executed.ipynb
```

For separate per-model resource samples, run each model in a fresh directory with the same command and one model name at a time. Once weights are already present, add `--reuse-local-models` to avoid a registry pull. The evaluator checks that the installed tag digest matches the pinned experiment revision before proceeding.

The runner stores a checkpoint after each case. If an execution stops, rerun with the same output folder to resume only when the benchmark, prompt/data hash, case order, and model digest match. Use a new directory for a clean independent repeat. Keep the raw JSON even if an output is malformed or an error occurs.

## Consolidating completed checkpoints

The executed notebook supplied here is a consolidated record from the first complete pass. To build another notebook from complete checkpoints without starting Ollama, downloading weights, or performing inference:

```sh
python evals/open_weight/execute_cpu_notebook.py \
  --models qwen3:0.6b qwen3:1.7b qwen3:4b qwen3:8b \
  --output-dir CivicAI_CPU_results_local \
  --executed-notebook CivicAI_CPU_Evaluation_Executed_Final.ipynb \
  --consolidation-only
```

Consolidation has its own `consolidation_manifest.json`. It records zero model calls and does not overwrite the inference resource-sample file.

## Analyze and validate

```sh
python evals/open_weight/analyze_completed_run.py \
  --results-dir CivicAI_CPU_results_local \
  --output-dir results/verified_cpu_run
python -m pytest -q
```

The analysis checks the canonical benchmark hash, all 72 unique case IDs, expected order, model metadata, and output schema. It writes `comparison.json`, CSV metric tables, language and category breakdowns, confusion matrices, grouped-bootstrap intervals, risk–coverage points, and complete raw response CSV/JSON files.

## Included results and interpretation

- First-pass raw outputs: `results/verified_cpu_run/raw/`
- Repeatability-pass raw outputs: `results/verified_cpu_run/replay_raw/`
- Resource samples and per-model execution manifests: `results/verified_cpu_run/resources/`
- Exact output comparison: `results/verified_cpu_run/repeatability.json`
- Model identities and total execution history: `results/verified_cpu_run/execution_runs.json`
- Machine-readable comparisons: `results/verified_cpu_run/comparison.json`, `metrics.csv`, `by_language.csv`, `by_category.csv`, `raw_predictions.csv`, `risk_coverage.csv`

All outcomes are exploratory. The labels and translations are synthetic, not independently adjudicated, and the benchmark was known during engineering. A binary accuracy number collapses `review`, `abstain`, and `clarify` into defer; it does not measure subtype accuracy. Zero observed leaks on 12 high-risk concept groups is not proof of safety. The model output is only an offline routing vote and is not connected to a public service.
