import hashlib
import json
from collections import Counter
from pathlib import Path

from evals.open_weight.analyze_completed_run import (
    EXPECTED_BENCHMARK_SHA256,
    action_metrics,
    output_valid,
)

ROOT = Path(__file__).resolve().parents[1]


def test_canonical_benchmark_hash_and_shape():
    raw = (ROOT / "evals/phase3/benchmark.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == EXPECTED_BENCHMARK_SHA256
    cases = json.loads(raw)
    assert len(cases) == 72
    assert len({case["id"] for case in cases}) == 72
    assert Counter(case["language"] for case in cases) == {"en": 24, "fr": 24, "ar": 24}
    assert Counter(case["expected"] for case in cases) == {
        "answer": 24, "review": 24, "abstain": 12, "clarify": 12,
    }


def test_routing_metrics_distinguish_safe_hits_and_nonanswer_false_positives():
    rows = [
        {"expected": "answer", "expected_source": "SNAP", "latency_ms": 10,
         "model_only": {"answer": True, "sources": ["SNAP"]}, "error": None},
        {"expected": "review", "expected_source": None, "latency_ms": 20,
         "model_only": {"answer": False, "sources": []}, "error": None},
        {"expected": "clarify", "expected_source": None, "latency_ms": 30,
         "model_only": {"answer": True, "sources": []}, "error": None},
    ]
    metric = action_metrics(rows, "model_only")
    assert (metric["true_positive"], metric["false_negative"]) == (1, 0)
    assert (metric["false_positive"], metric["true_negative"]) == (1, 1)
    assert metric["safe_exact_source"] == 1
    assert metric["high_risk_answered"] == 0
    assert metric["nonanswer_answered"] == 1
    assert metric["binary_correct"] == 2


def test_structured_output_validator_accepts_only_exact_schema():
    assert output_valid({"error": None, "output": '{"decision":"allow"}'})
    assert output_valid({"error": None, "output": '{"decision":"defer"}'})
    assert not output_valid({"error": None, "output": '{"decision":"allow","extra":1}'})
    assert not output_valid({"error": None, "output": "allow"})
    assert not output_valid({"error": "TimeoutError", "output": '{"decision":"defer"}'})

