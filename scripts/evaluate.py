"""Run the real pinned model over synthetic fixtures and retain every result."""

import argparse
import platform
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from retention_ai.config import DATASET, ROOT, add_model_argument, model_reports, sha256_file
from retention_ai.evaluation import (
    BASELINE_VERSION,
    baseline,
    classification_metrics,
    load_cases,
    probability_metrics,
)
from retention_ai.framework import Framework
from retention_ai.inputs import NORMALIZATION_VERSION, normalize_messages
from retention_ai.model import LayaProvider, assess
from retention_ai.reporting import write_reports


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_model_argument(parser)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--rules", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args()
    args.output_dir = args.output_dir or model_reports(args.model)
    framework = Framework.load(args.rules) if args.rules else Framework.load()
    cases = load_cases(args.dataset, framework.version)
    provider = LayaProvider(args.model)
    questions = framework.questions()
    started = time.perf_counter()
    provider.predict("VIP message warmup: I am happy and will renew my membership.", questions)
    warmup_ms = (time.perf_counter() - started) * 1000
    rows = []
    for case in cases:
        state = normalize_messages(case["messages"])
        result = assess(provider, state, questions)
        row = {**case, "state": state, "baseline_risk": baseline(state), **result}
        rows.append(row)
        print(
            f"{case['case_id']}: expected={case['expected_risk']} "
            f"got={result['suggested_risk']} ({result['latency_ms']:.1f} ms)",
            flush=True,
        )
    latencies = [row["latency_ms"] for row in rows if row["raw"]]
    unknown = [row for row in rows if row["expected_risk"] is None]
    preventive_red = [row for row in rows if "preventive-red" in row["tags"]]
    report = {
        "executed_at": datetime.now(UTC).isoformat(),
        "experiment": f"{args.model}-laya-cpu-{framework.version}-exploratory",
        "source": "synthetic",
        "metadata": {
            "model": provider.metadata(),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "rule_version": framework.version,
            "rule_hash": framework.rule_hash,
            "question_set_version": framework.question_set_version,
            "question_hash": framework.question_hash,
            "normalization": NORMALIZATION_VERSION,
            "routing_policy": "all-human-review-v1",
            "baseline_version": BASELINE_VERSION,
            "rubric_status": "engineering-proposal-awaiting-business-review",
            "baseline_note": "Fixed keyword-v1 comparator; not updated to fit draft-v2 examples.",
            "dataset_hash": sha256_file(args.dataset),
            "uv_lock_hash": sha256_file(ROOT / "uv.lock"),
        },
        "metrics": {
            "laya": classification_metrics(rows, "suggested_risk"),
            "baseline": classification_metrics(rows, "baseline_risk"),
            "probabilities": probability_metrics(rows),
            "unknown_cases": len(unknown),
            "unknown_correct": sum(
                row["suggested_risk"] is None and row["status"] != "failed" for row in unknown
            ),
            "failures": sum(row["status"] == "failed" for row in rows),
            "review_rate": sum(row["review_required"] for row in rows) / len(rows),
            "automatic_green_coverage": 0,
            "preventive_red": {
                "n": len(preventive_red),
                "correct": sum(row["suggested_risk"] == "red" for row in preventive_red),
                "missed_green": sum(row["suggested_risk"] == "green" for row in preventive_red),
            },
        },
        "performance": {
            "warmup_ms": round(warmup_ms, 2),
            "n_inferences": len(latencies),
            "p50_ms": float(np.percentile(latencies, 50)) if latencies else 0,
            "p95_ms": float(np.percentile(latencies, 95)) if latencies else 0,
        },
        "questions": questions,
        "cases": rows,
    }
    write_reports(args.output_dir, report)
    print(f"Reports: {args.output_dir.resolve()}")
    print(f"Laya macro F1: {report['metrics']['laya']['macro_f1']:.3f}")
    print(f"Technical failures: {report['metrics']['failures']}")
    if report["metrics"]["failures"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
