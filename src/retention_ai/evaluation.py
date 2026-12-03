"""Exploratory metrics and a deliberately simple deterministic baseline."""

import json
import re
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

from retention_ai.config import RISKS

BASELINE_VERSION = "keyword-v1"


def load_cases(path: Path, rule_version: str) -> list[dict]:
    cases = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    if not cases or len({case["case_id"] for case in cases}) != len(cases):
        raise ValueError("Dataset must be nonempty with unique case IDs")
    for case in cases:
        if case.get("source") != "synthetic":
            raise ValueError("This runner accepts synthetic fixtures only")
        if case.get("rule_version") != rule_version:
            raise ValueError(f"Rubric mismatch: {case['case_id']}")
        if case["expected_risk"] not in (*RISKS, None):
            raise ValueError(f"Invalid gold label: {case['case_id']}")
    return cases


def baseline(state: str) -> str | None:
    """Keyword heuristic for comparison, not an implementation of business policy.

    Both this heuristic and the examples were authored for exploration. There is
    no independent or blinded evaluation, and its accuracy does not generalize.
    """
    if not state.strip():
        return None
    text = state.lower().split("\n\n")[-1]
    if re.search(r"withdraw.*cancellation|keep my membership active", text):
        return "green"
    if re.search(
        r"please cancel|cancel my membership|am cancelling|will not renew|end my membership|"
        r"terminate my subscription|chosen not to continue|close my membership|stop the renewal",
        text,
    ):
        return "red"
    if re.search(
        r"unsure|undecided|not seeing results|hard to afford|might cancel|deeply unhappy|"
        r"very disappointed|questioning whether|not met my expectations|serious change",
        text,
    ):
        return "orange"
    if re.search(
        r"missed|small concern|less engaged|forgot|repetitive|minor inconvenience|"
        r"a little hard|haven't opened",
        text,
    ):
        return "yellow"
    return "green"


def classification_metrics(rows: list[dict], key: str) -> dict:
    known = [row for row in rows if row["expected_risk"] in RISKS]
    if not known:
        raise ValueError("Metrics need at least one labeled color")
    gold = [row["expected_risk"] for row in known]
    predicted = [row.get(key) or "unknown" for row in known]
    precision, recall, f1, support = precision_recall_fscore_support(
        gold,
        predicted,
        labels=list(RISKS),
        zero_division=0,
    )
    n_risky = sum(label != "green" for label in gold)
    n_predicted_green = predicted.count("green")
    false_green = sum(a != "green" and b == "green" for a, b in zip(gold, predicted, strict=True))
    return {
        "n_labeled": len(known),
        "accuracy": float(accuracy_score(gold, predicted)),
        "macro_f1": float(np.mean(f1)),
        "unknown_on_labeled": predicted.count("unknown"),
        "per_color": {
            risk: {
                "precision": float(precision[i]),
                "recall": float(recall[i]),
                "f1": float(f1[i]),
                "support": int(support[i]),
            }
            for i, risk in enumerate(RISKS)
        },
        "confusion_labels": [*RISKS, "unknown"],
        "confusion_matrix": confusion_matrix(
            gold,
            predicted,
            labels=[*RISKS, "unknown"],
        ).tolist(),
        "red_to_green": sum(
            a == "red" and b == "green" for a, b in zip(gold, predicted, strict=False)
        ),
        "non_green_to_green": false_green,
        "n_risky": n_risky,
        "n_predicted_green": n_predicted_green,
        "false_green_share": false_green / n_predicted_green if n_predicted_green else None,
        "non_green_classification_recall": (
            sum(a != "green" and b in RISKS[1:] for a, b in zip(gold, predicted, strict=True))
            / n_risky
            if n_risky
            else None
        ),
    }


def probability_metrics(rows: list[dict]) -> dict:
    valid = [row for row in rows if row["expected_risk"] in RISKS and row.get("raw")]
    if not valid:
        return {"n": 0, "brier_multiclass": None, "ece_10_bins": None}
    matrix = np.array(
        [[row["raw"]["answers"]["risk"]["probabilities"][key] for key in RISKS] for row in valid]
    )
    gold = np.array([RISKS.index(row["expected_risk"]) for row in valid])
    targets = np.eye(len(RISKS))[gold]
    confidence = matrix.max(axis=1)
    correct = matrix.argmax(axis=1) == gold
    bins = np.minimum((confidence * 10).astype(int), 9)
    ece = 0.0
    for index in range(10):
        mask = bins == index
        if mask.any():
            ece += mask.mean() * abs(correct[mask].mean() - confidence[mask].mean())
    return {
        "n": len(valid),
        "brier_multiclass": float(((matrix - targets) ** 2).sum(axis=1).mean()),
        "ece_10_bins": float(ece),
        "note": "Descriptive only: small synthetic exploratory set; no calibration claims.",
    }
