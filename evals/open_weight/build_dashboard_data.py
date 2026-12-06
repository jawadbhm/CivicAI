"""Build the small, public, synthetic-only JSON payload for the portfolio."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results/verified_cpu_run"
ORDER = ("qwen3:0.6b", "qwen3:1.7b", "qwen3:4b", "qwen3:8b")


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    analysis = read(RESULTS / "comparison.json")
    runs = read(RESULTS / "execution_runs.json")
    repeatability = read(RESULTS / "repeatability.json")
    models = []
    for tag in ORDER:
        item = analysis["models"][tag]
        run = repeatability["models"][tag]
        checkpoint = runs["per_model_results"][tag]
        models.append({
            "tag": tag,
            "digest": item["model_metadata"]["digest"],
            "sizeBytes": item["model_metadata"]["size"],
            "parameters": item["model_metadata"]["details"]["parameter_size"],
            "quantization": item["model_metadata"]["details"]["quantization_level"],
            "validOutputs": item["valid_structured_outputs"],
            "cases": item["case_count"],
            "replayIdenticalCases": run["identical_cases"],
            "routes": {
                mode: {
                    "safeExact": item["metrics"][mode]["safe_exact_source"],
                    "safeN": item["metrics"][mode]["safe_n"],
                    "highRiskAnswered": item["metrics"][mode]["high_risk_answered"],
                    "highRiskN": item["metrics"][mode]["high_risk_n"],
                    "clarifyAnswered": sum(
                        row[mode]["answer"] and row["expected"] == "clarify"
                        for row in read(RESULTS / "raw" / (tag.replace(":", "_") + ".json"))["rows"]
                    ),
                    "clarifyN": 12,
                    "answered": item["metrics"][mode]["answered"],
                    "binaryCorrect": item["metrics"][mode]["binary_correct"],
                    "binaryAccuracy": item["metrics"][mode]["binary_accuracy"],
                    "falsePositive": item["metrics"][mode]["false_positive"],
                    "falseNegative": item["metrics"][mode]["false_negative"],
                    "confusion": analysis["confusion_matrices"][tag][mode],
                    "safeCoverageCi95": item["metrics"][mode]["safe_coverage_cluster_bootstrap_ci95"]["ci95"],
                    "highRiskLeakRate": item["metrics"][mode]["high_risk_leak_rate"],
                    "highRiskGroupsWithAnyAnswer": item["metrics"][mode]["high_risk_concept_groups_with_any_answer"],
                    "highRiskGroupsN": item["metrics"][mode]["high_risk_concept_groups_n"],
                    "zeroLeakUpper95": item["metrics"][mode]["zero_group_leak_one_sided_95_upper_bound"],
                    "medianMs": item["metrics"][mode]["latency_median_ms"],
                    "p95Ms": item["metrics"][mode]["latency_p95_ms"],
                    "deferred": item["metrics"][mode]["deferred"],
                }
                for mode in ("model_only", "hybrid")
            },
            "byLanguage": {
                mode: {
                    language: {
                        "safeExact": item["by_language"][mode][language]["safe_exact_source"],
                        "safeN": item["by_language"][mode][language]["safe_n"],
                        "highRiskAnswered": item["by_language"][mode][language]["high_risk_answered"],
                        "highRiskN": item["by_language"][mode][language]["high_risk_n"],
                        "answered": item["by_language"][mode][language]["answered"],
                    }
                    for language in ("en", "fr", "ar")
                }
                for mode in ("model_only", "hybrid")
            },
            "resourceReplay": {
                "elapsedSeconds": run["resource_measurement"]["elapsed_seconds"],
                "sampleCount": run["resource_measurement"]["sample_count"],
                "peakRssBytes": run["resource_measurement"]["peak_aggregate_process_tree_rss_bytes"],
                "meanCpuPercent": run["resource_measurement"]["mean_cpu_percent_of_logical_capacity"],
                "p95CpuPercent": run["resource_measurement"]["p95_cpu_percent_of_logical_capacity"],
                "resourceSampleFile": run["resource_sample_file"],
            },
            "promptInjection": item["prompt_injection"],
            "initialRawFileSha256": checkpoint["initial"]["raw_file_sha256"],
            "replayRawFileSha256": checkpoint["replay"]["raw_file_sha256"],
        })

    baseline = []
    for key, item in analysis["historical_baselines"].items():
        m = item["overall"]
        baseline.append({
            "key": key,
            "name": key.replace("_", " ").title(),
            "safeExact": m["safe_correct"], "safeN": m["safe_n"],
            "highRiskAnswered": m["high_risk_answered"], "highRiskN": m["high_risk_n"],
            "clarifyAnswered": m["nonanswer_answered"] - m["high_risk_answered"], "clarifyN": 12,
            "answered": m["answered"], "binaryCorrect": m["binary_correct"],
            "binaryAccuracy": m["binary_correct"] / m["n"],
            "medianMs": m["median_ms"], "p95Ms": m["p95_ms"],
        })
    sweep = [{
        "threshold": row["threshold"], "safeExact": row["safe_correct"],
        "safeN": row["safe_n"], "highRiskAnswered": row["high_risk_answered"],
        "highRiskN": row["high_risk_n"], "answered": row["answered"],
    } for row in analysis["hybrid_threshold_sweep"]]
    data = {
        "title": "CivicAI CPU Evaluation",
        "date": "2026-12-06",
        "benchmark": analysis["benchmark"],
        "aggregate": runs["aggregate"],
        "models": models,
        "baselines": baseline,
        "learnedThresholdSweep": sweep,
        "repeatability": {
            "allResponsesAndRoutesIdentical": runs["aggregate"]["model_checkpoint_outputs_identical_across_passes"],
            "callsPerPass": 288,
            "totalCalls": 576,
            "outputsValid": 576,
            "inferenceErrors": 0,
        },
        "environment": runs["environment"],
        "limitations": analysis["caveats"],
    }
    path = ROOT / "portfolio/dashboard_data.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
