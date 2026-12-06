"""Execute the self-contained CPU evaluation notebook without a Jupyter TCP kernel.

Ollama runs locally with cloud features disabled. Only an explicit allowlist of
non-secret environment settings is passed to Ollama and model-download processes.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import csv
import hashlib
import io
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

import nbformat
import psutil


ROOT = Path(__file__).resolve().parents[2]
MODEL_CHOICES = ("qwen3:0.6b", "qwen3:1.7b", "qwen3:4b", "qwen3:8b")


def allowed_parent_environment() -> dict[str, str]:
    # Read only runtime paths, locale, and proxy settings. Never enumerate or
    # copy the full environment, which could contain API keys or other secrets.
    keys = (
        "PATH", "HOME", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY",
        "http_proxy", "https_proxy", "no_proxy", "ALL_PROXY", "all_proxy",
        "BUNDLE_HTTP", "BUNDLE_HTTPS", "BUNDLE_NO", "LANG", "LC_ALL", "TMPDIR",
    )
    return {key: os.environ[key] for key in keys if key in os.environ}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", choices=MODEL_CHOICES,
                        default=["qwen3:0.6b", "qwen3:1.7b"])
    parser.add_argument("--output-dir", default="CivicAI_CPU_results_local")
    parser.add_argument("--executed-notebook",
                        default="CivicAI_CPU_Evaluation_Executed.ipynb")
    parser.add_argument("--consolidation-only", action="store_true",
                        help="Assemble an executed notebook from complete checkpoints without model downloads or inference.")
    parser.add_argument("--reuse-local-models", action="store_true",
                        help="Use model tags already installed in the local Ollama store without a registry pull.")
    args = parser.parse_args()

    source = ROOT / "CivicAI_CPU_Evaluation.ipynb"
    output_notebook = ROOT / args.executed_notebook
    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    model_dir = ROOT.parent.parent / "ollama_models"

    if args.consolidation_only:
        if args.reuse_local_models:
            raise ValueError("--reuse-local-models is only relevant to inference runs")
        for model in args.models:
            checkpoint = output_dir / (model.replace(":", "_") + ".json")
            if not checkpoint.exists():
                raise FileNotFoundError(f"Missing completed checkpoint for {model}: {checkpoint}")
            state = json.loads(checkpoint.read_text(encoding="utf-8"))
            if not state.get("complete") or len(state.get("rows", [])) != 72:
                raise ValueError(f"Checkpoint for {model} is not complete")

    safe_env = allowed_parent_environment()
    os.environ.clear()
    os.environ.update(safe_env)
    local_ollama_bin = ROOT / ".tools" / "ollama" / "bin"
    venv_bin = ROOT / ".venv" / "bin"
    current_path = os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin")
    os.environ["PATH"] = os.pathsep.join((str(local_ollama_bin), str(venv_bin), current_path))
    os.environ["OLLAMA_MODELS"] = str(model_dir)
    os.environ["OLLAMA_NO_CLOUD"] = "1"
    os.environ["OLLAMA_HOST"] = "127.0.0.1:11434"
    os.environ["OLLAMA_NUM_PARALLEL"] = "1"
    os.environ["OLLAMA_MAX_LOADED_MODELS"] = "1"
    os.environ["MPLBACKEND"] = "Agg"

    if not source.exists():
        raise FileNotFoundError(source)
    if not args.consolidation_only and not (local_ollama_bin / "ollama").exists():
        raise FileNotFoundError("Local Ollama binary is missing: " + str(local_ollama_bin / "ollama"))

    nb = nbformat.read(source, as_version=4)
    nb.metadata.kernelspec = {
        "display_name": "Python 3 (CivicAI CPU)",
        "language": "python",
        "name": "python3",
    }
    nb.metadata.language_info = {"name": "python", "version": platform.python_version()}

    for cell in nb.cells:
        if args.consolidation_only and cell.cell_type == "code" and "Do not run without a GPU" in cell.source:
            cell.source = (
                "# Consolidation mode: no server, model download, or inference is started.\n"
                "print('Using complete local checkpoints; this notebook assembly performs no model calls.')\n"
            )
            continue
        if args.consolidation_only and cell.cell_type == "code" and "run_model(model,DATA,path,meta)" in cell.source:
            cell.source = (
                "for model in selected:\n"
                "    path=OUT/(model.replace(':','_')+'.json')\n"
                "    if not path.exists(): raise FileNotFoundError(path)\n"
                "    state=json.loads(path.read_text())\n"
                "    if not state.get('complete') or len(state.get('rows',[]))!=72: raise ValueError('Incomplete checkpoint: '+model)\n"
                "    if state.get('config',{}).get('benchmark_sha256')!=DATA['benchmark_sha256']: raise ValueError('Benchmark checksum mismatch: '+model)\n"
                "    print('Reused complete raw checkpoint:',model,'| rows:',len(state['rows']),'| no inference performed')\n"
            )
            continue
        if args.reuse_local_models and cell.cell_type == "code" and "run_model(model,DATA,path,meta)" in cell.source:
            cell.source = cell.source.replace(
                "subprocess.run(['ollama','pull',model],env=env,check=True)",
                "print('Using already-installed local weights; registry pull skipped:',model)",
            )
        if cell.cell_type == "code" and "RUN_QWEN_06B = False" in cell.source:
            cell.source = cell.source.replace(
                "RUN_QWEN_06B = False", "RUN_QWEN_06B = ('qwen3:0.6b' in " + repr(args.models) + ")"
            ).replace(
                "RUN_QWEN_17B = True", "RUN_QWEN_17B = ('qwen3:1.7b' in " + repr(args.models) + ")"
            ).replace(
                "RUN_QWEN_4B = False", "RUN_QWEN_4B = ('qwen3:4b' in " + repr(args.models) + ")"
            ).replace(
                "RUN_QWEN_8B = False", "RUN_QWEN_8B = ('qwen3:8b' in " + repr(args.models) + ")"
            )
            cell.source = cell.source.replace(
                "Path.cwd() / 'CivicAI_CPU_results'",
                "Path.cwd() / " + repr(args.output_dir),
            )
        if cell.cell_type == "markdown" and cell.source.startswith(
            "# CivicAI | CPU-only open-weight evaluation"
        ):
            if args.consolidation_only:
                opening = (
                    "# CivicAI | CPU-only open-weight evaluation — consolidated record\n\n"
                    "**Record type:** Consolidated from completed, checkpointed CPU runs. This notebook assembly reuses raw outputs and performs no new model inference or model download.\n\n"
                    "Actual inference was performed in separate runs recorded in `results/verified_cpu_run/execution_runs.json`. The raw, genuine local outputs for each model are included below.\n\n"
                )
            else:
                opening = (
                "# CivicAI | CPU-only open-weight evaluation — executed run\n\n"
                "**Execution:** " + ", then ".join(args.models)
                + " using local Ollama CPU inference. No GPU or paid API is used.\n\n"
                )
            cell.source = opening + (
                "The frozen 72-scenario benchmark and routing records are checksum-verified. "
                "The model receives only the synthetic question and language, not the expected "
                "label. Raw outputs, malformed responses, inference errors, tokens, latency, "
                "model digests, and checkpoints are retained.\n\n"
                "Labels are synthetic and were not independently adjudicated. Results do not "
                "establish real-world safety or support eligibility decisions. No resident data "
                "is used.\n"
            )
        if cell.cell_type == "markdown" and cell.source.startswith("## 1. Choose CPU models"):
            cell.source = (
                "## 1. Models and output location\n"
                "This run evaluates the selected CPU models in increasing size using the same "
                "frozen benchmark and prompt."
            )

    # Store pull output in the notebook, including registry failures.
    for cell in nb.cells:
        if cell.cell_type == "code" and (
            "run_model(model,DATA,path,meta)" in cell.source
            or "Reused complete raw checkpoint:" in cell.source
        ):
            old = "subprocess.run(['ollama','pull',model],env=env,check=True)"
            if old in cell.source:
                cell.source = cell.source.replace(
                    old,
                    "pull_result=subprocess.run(['ollama','pull',model],env=env,check=True,"
                    "text=True,capture_output=True)\n"
                    "        print(pull_result.stdout,end='')\n"
                    "        if pull_result.stderr: print(pull_result.stderr,end='',file=sys.stderr)",
                )
            if args.consolidation_only:
                download_block = (
                    "pull_result=subprocess.run(['ollama','pull',model],env=env,check=True,"
                    "text=True,capture_output=True)\n"
                    "        print(pull_result.stdout,end='')\n"
                    "        if pull_result.stderr: print(pull_result.stderr,end='',file=sys.stderr)"
                )
                cell.source = cell.source.replace(
                    download_block,
                    "print('Reusing verified local model metadata and completed checkpoint; no download or inference.')",
                )
            old_except = (
                "except Exception as exc:\n"
                "        print('Model incomplete:',model,type(exc).__name__,str(exc)[:300])"
            )
            new_except = (
                "except Exception as exc:\n"
                "        if isinstance(exc,subprocess.CalledProcessError):\n"
                "            print('Model pull stdout:',exc.stdout or '')\n"
                "            print('Model pull stderr:',exc.stderr or '',file=sys.stderr)\n"
                "        print('Model incomplete:',model,type(exc).__name__,str(exc)[:300])"
            )
            if old_except in cell.source:
                cell.source = cell.source.replace(old_except, new_except)

    raw_output_cell = nbformat.v4.new_code_cell(
        """for model in selected:
    path=OUT/(model.replace(':','_')+'.json')
    if not path.exists():
        continue
    state=json.loads(path.read_text())
    print(f'RAW BENCHMARK OUTPUTS — {model} — {len(state["rows"])} rows')
    if state.get('warmup'):
        print('WARMUP',json.dumps(state['warmup'],ensure_ascii=False,separators=(',',':')))
    for row in state['rows']:
        print(json.dumps({
            'id':row['id'],'language':row['language'],'expected':row['expected'],
            'raw_output':row['output'],'error':row['error'],'vote':row['vote'],
            'model_only_answer':row['model_only']['answer'],
            'hybrid_answer':row['hybrid']['answer']
        },ensure_ascii=False,separators=(',',':')))
"""
    )
    for i, cell in enumerate(nb.cells):
        if cell.cell_type == "code" and "run_model(model,DATA,path,meta)" in cell.source:
            nb.cells.insert(i + 1, raw_output_cell)
            break

    nb.cells.append(nbformat.v4.new_code_cell(
        """# Stop only the local server started by this notebook.
if globals().get('SERVER') is not None and SERVER.poll() is None:
    SERVER.terminate()
    try:
        SERVER.wait(timeout=15)
    except subprocess.TimeoutExpired:
        SERVER.kill()
        SERVER.wait(timeout=5)
    print('Stopped the notebook-started local Ollama server.')
if globals().get('LOG') is not None and not LOG.closed:
    LOG.flush()
    LOG.close()
"""
    ))
    nbformat.write(nb, output_notebook)

    log_path = output_dir / "execution_log.txt"
    log_file = log_path.open("a" if args.consolidation_only else "w", encoding="utf-8")
    log_lock = threading.Lock()

    def log(message: str) -> None:
        with log_lock:
            line = str(message)
            log_file.write(line + "\n")
            log_file.flush()
            print(line, flush=True)

    root = psutil.Process()
    started = time.monotonic()
    cpu_count = max(1, psutil.cpu_count(logical=True) or os.cpu_count() or 1)
    samples: list[dict[str, object]] = []
    stop = threading.Event()
    tracked: dict[int, tuple[float, tuple[str, ...]]] = {}
    prior = (started, 0.0)
    previous_progress: dict[str, object] = {}
    previous_storage = -1

    def process_stats():
        try:
            processes = [root] + root.children(recursive=True)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            processes = [root]
        cpu = rss = 0.0
        alive = []
        for process in {p.pid: p for p in processes}.values():
            try:
                created = process.create_time()
                times = process.cpu_times()
                rss += process.memory_info().rss
                cpu += times.user + times.system
                alive.append(process.pid)
                tracked[process.pid] = (created, tuple(process.cmdline()))
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        return cpu, rss, alive

    def disk_bytes(path: Path) -> int:
        try:
            return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())
        except Exception:
            return 0

    def progress_snapshot():
        progress = {}
        for path in output_dir.glob("qwen3_*.json"):
            try:
                state = json.loads(path.read_text(encoding="utf-8"))
                progress[path.stem] = {
                    "cases": len(state.get("rows", [])),
                    "warmup_recorded": bool(state.get("warmup")),
                    "complete": bool(state.get("complete")),
                }
            except Exception:
                continue
        return progress

    def monitor():
        nonlocal prior, previous_progress, previous_storage
        next_status = time.monotonic() + 15
        while not stop.wait(0.5):
            now = time.monotonic()
            cpu, rss, pids = process_stats()
            previous_time, previous_cpu = prior
            cpu_pct = max(0.0, (cpu - previous_cpu) / max(0.001, (now - previous_time) * cpu_count) * 100.0)
            prior = (now, cpu)
            stored = disk_bytes(model_dir)
            sample = {
                "elapsed_seconds": round(now - started, 2),
                "cpu_percent_of_logical_capacity": round(cpu_pct, 3),
                "aggregate_process_tree_rss_bytes": int(rss),
                "process_count": len(pids),
                "model_storage_bytes": stored,
            }
            samples.append(sample)
            progress = progress_snapshot()
            if progress != previous_progress or stored - previous_storage > 100 * 1024**2:
                log("[progress] " + json.dumps(progress, sort_keys=True)
                    + " model_storage_MiB=" + str(round(stored / 1024**2, 1))
                    + " cpu_pct=" + str(round(cpu_pct, 1))
                    + " rss_GiB=" + str(round(rss / 1024**3, 2)))
                previous_progress = progress
                previous_storage = stored
            if now >= next_status:
                log("[monitor] elapsed_min=" + str(round((now - started) / 60, 1))
                    + " cpu_pct=" + str(round(cpu_pct, 1))
                    + " rss_GiB=" + str(round(rss / 1024**3, 2))
                    + " free_disk_GiB=" + str(round(psutil.disk_usage(ROOT).free / 1024**3, 2)))
                next_status = now + 30

    monitor_thread = threading.Thread(target=monitor, daemon=True)
    monitor_thread.start()
    namespace = {"__name__": "__main__"}
    execution_error = None
    execution_count = 0
    try:
        for index, cell in enumerate(nb.cells):
            if cell.cell_type != "code":
                continue
            execution_count += 1
            cell_out = io.StringIO()
            cell_err = io.StringIO()
            cell_started = time.monotonic()
            with contextlib.redirect_stdout(cell_out), contextlib.redirect_stderr(cell_err):
                exec(compile(cell.source, f"<CivicAI notebook cell {index}>", "exec"), namespace)
            stdout = cell_out.getvalue()
            stderr = cell_err.getvalue()
            cell.execution_count = execution_count
            cell.outputs = []
            if stdout:
                cell.outputs.append(nbformat.v4.new_output("stream", name="stdout", text=stdout))
            if stderr:
                cell.outputs.append(nbformat.v4.new_output("stream", name="stderr", text=stderr))
            if "fig.savefig(OUT/'comparison.png'" in cell.source:
                image = output_dir / "comparison.png"
                if image.exists():
                    cell.outputs.append(nbformat.v4.new_output(
                        "display_data",
                        data={"image/png": base64.b64encode(image.read_bytes()).decode("ascii")},
                        metadata={},
                    ))
            nbformat.write(nb, output_notebook)
            log(f"[cell] {index} executed in {time.monotonic()-cell_started:.1f}s; "
                f"stdout_chars={len(stdout)} stderr_chars={len(stderr)}")
    except Exception as error:
        execution_error = f"{type(error).__name__}: {error}"
        log("[runner] CELL EXECUTION ERROR: " + execution_error)
    finally:
        stop.set()
        monitor_thread.join(timeout=3)
        # Terminate only Ollama server processes created beneath this executor.
        for pid, (created, _) in tracked.items():
            try:
                process = psutil.Process(pid)
                command = process.cmdline()
                if (abs(process.create_time() - created) < 0.01
                        and "ollama" in " ".join(command).lower()
                        and "serve" in command):
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except psutil.TimeoutExpired:
                        process.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

    nbformat.write(nb, output_notebook)
    nbformat.validate(nb)
    cpu_values = [float(sample["cpu_percent_of_logical_capacity"]) for sample in samples]
    rss_values = [int(sample["aggregate_process_tree_rss_bytes"]) for sample in samples]
    duration = time.monotonic() - started
    if not args.consolidation_only:
        with (output_dir / "resource_samples.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=[
                "elapsed_seconds", "cpu_percent_of_logical_capacity",
                "aggregate_process_tree_rss_bytes", "process_count", "model_storage_bytes",
            ])
            writer.writeheader()
            writer.writerows(samples)

    baseline_cases = ROOT / "evals" / "phase3" / "case_results.json"
    if baseline_cases.exists():
        shutil.copy2(baseline_cases, output_dir / "baseline_case_results.json")
    comparison_path = output_dir / "comparison.json"
    comparison = json.loads(comparison_path.read_text()) if comparison_path.exists() else {}
    models_with_records = {}
    case_calls = warmup_calls = 0
    reused_checkpoint_case_rows = 0
    for model in args.models:
        file = output_dir / (model.replace(":", "_") + ".json")
        if not file.exists():
            continue
        state = json.loads(file.read_text())
        models_with_records[model] = state.get("config", {}).get("model", {})
        if args.consolidation_only:
            reused_checkpoint_case_rows += len(state.get("rows", []))
        else:
            case_calls += len(state.get("rows", []))
            warmup_calls += int(bool(state.get("warmup")))

    resource = None if args.consolidation_only else {
        "elapsed_seconds": round(duration, 2),
        "sampling_interval_seconds": 0.5,
        "sample_count": len(samples),
        "peak_aggregate_process_tree_rss_bytes": max(rss_values) if rss_values else None,
        "mean_cpu_percent_of_logical_capacity": round(statistics.mean(cpu_values), 3) if cpu_values else None,
        "p95_cpu_percent_of_logical_capacity": round(sorted(cpu_values)[int(.95*(len(cpu_values)-1))], 3) if cpu_values else None,
        "peak_cpu_percent_of_logical_capacity": max(cpu_values) if cpu_values else None,
        "memory_note": "Aggregate process-tree RSS may double-count shared memory mappings.",
    }
    manifest = {
        "experiment": "CivicAI CPU-only open-weight inference",
        "created_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "execution_method": (
            "Notebook consolidation from completed, checksum-verified checkpoints; no model download or inference."
            if args.consolidation_only else
            "In-process execution of notebook code cells; Jupyter TCP kernel startup is restricted."
        ),
        "models_requested_in_order": args.models,
        "models_with_records": models_with_records,
        "checkpoint_case_rows_reused": reused_checkpoint_case_rows,
        "benchmark_sha256": comparison.get("benchmark_sha256"),
        "benchmark_cases": 72,
        "benchmark_case_calls": case_calls,
        "preflight_warmup_calls": warmup_calls,
        "actual_inference_in_this_execution": bool(case_calls or warmup_calls),
        "consolidation_only": args.consolidation_only,
        "runtime": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_model": next((line.split(":", 1)[1].strip()
                               for line in Path("/proc/cpuinfo").read_text().splitlines()
                               if line.lower().startswith("model name")), None),
            "logical_cpus": cpu_count,
            "system_memory_total_bytes": psutil.virtual_memory().total,
            "disk_free_after_bytes": psutil.disk_usage(ROOT).free,
            "ollama_model_storage_bytes": disk_bytes(model_dir),
            "ollama_no_cloud": True,
            "num_gpu": 0,
            "inference_threads": 4,
            "context_tokens": 2048,
        },
        "resource_measurement": resource,
        "paid_api_expenditure_usd": 0.0,
        "execution_error": execution_error,
        "notebook_sha256": hashlib.sha256(output_notebook.read_bytes()).hexdigest(),
        "baseline_case_results_sha256": hashlib.sha256(baseline_cases.read_bytes()).hexdigest()
            if baseline_cases.exists() else None,
    }
    attempts = [
        {
            "attempt": 1,
            "status": "failed_before_cell_execution",
            "component": "Jupyter kernel startup",
            "error": "Kernel died before replying to kernel_info; sandbox restricts local TCP/network-interface operations.",
            "model_downloaded": False,
            "inference_calls": 0,
            "paid_api_expenditure_usd": 0.0,
        },
        {
            "attempt": 2,
            "status": "model_pull_failed_before_inference",
            "component": "Ollama registry proxy",
            "error": "Proxy port 38285 was stale; registry connection was refused for qwen3:0.6b and qwen3:1.7b.",
            "model_downloaded": False,
            "inference_calls": 0,
            "paid_api_expenditure_usd": 0.0,
        },
        {
            "attempt": 3,
            "status": "in_process_execution",
            "models_with_records": list(models_with_records),
            "benchmark_case_calls": case_calls,
            "preflight_warmup_calls": warmup_calls,
            "execution_error": execution_error,
            "paid_api_expenditure_usd": 0.0,
        },
    ]
    if args.consolidation_only:
        (output_dir / "consolidation_manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    else:
        (output_dir / "execution_manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (output_dir / "execution_attempts.json").write_text(
            json.dumps(attempts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    log_file.close()

    archive = ROOT / "CivicAI_CPU_Results.zip"
    if archive.exists():
        archive.unlink()
    shutil.make_archive(str(archive.with_suffix("")), "zip", root_dir=output_dir)
    print("[runner] FINAL " + json.dumps(manifest, ensure_ascii=False), flush=True)
    print("[runner] archive=" + str(archive) + " bytes=" + str(archive.stat().st_size), flush=True)
    return 0 if execution_error is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
