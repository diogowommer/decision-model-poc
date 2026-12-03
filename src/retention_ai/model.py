"""A pinned, offline, CPU-only adapter for the classic Laya checkpoint."""

import importlib.metadata
import math
import os
import time
import warnings
from pathlib import Path

from retention_ai.config import CACHE, RISKS, read_model_lock


class InferenceError(ValueError):
    """A result cannot be accepted; retain human review."""


def validate_response(result: dict, questions: dict, *, require_truncation: bool = True) -> None:
    if require_truncation and not isinstance(result.get("usage", {}).get("truncated"), bool):
        raise InferenceError("missing_truncation_status")
    if result.get("usage", {}).get("truncated"):
        raise InferenceError("input_truncated")
    if not isinstance(result.get("answers"), dict):
        raise InferenceError("invalid_answers")
    for name, question in questions.items():
        answer = result["answers"].get(name, {})
        kind = question["type"]
        if answer.get("type") != kind:
            raise InferenceError(f"invalid_type:{name}")
        if kind == "noul":
            value = answer.get("noul")
            if not _probability(value):
                raise InferenceError(f"invalid_noul:{name}")
            continue
        probabilities = answer.get("probabilities", {})
        expected = (
            set(question["criteria"])
            if kind == "choice"
            else {str(i) for i in range(len(question["criteria"]))}
        )
        if (
            set(probabilities) != expected
            or not all(_probability(value) for value in probabilities.values())
            or not math.isclose(
                sum(probabilities.values()),
                1.0,
                # Laya serializes each probability to 4 decimal places.
                abs_tol=len(expected) * 0.00005 + 1e-9,
                rel_tol=0,
            )
        ):
            raise InferenceError(f"invalid_probabilities:{name}")
        if kind == "choice" and answer.get("choice") not in expected:
            raise InferenceError(f"invalid_choice:{name}")
        if kind == "choice" and probabilities[answer["choice"]] < max(probabilities.values()):
            raise InferenceError(f"choice_disagrees_with_probabilities:{name}")
        if kind == "score":
            value = answer.get("score")
            if (
                isinstance(value, bool)
                or not isinstance(value, (float, int))
                or not math.isfinite(value)
                or not (0 <= value <= len(question["criteria"]) - 1)
            ):
                raise InferenceError(f"invalid_score:{name}")


def _probability(value: object) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (float, int))
        and math.isfinite(value)
        and 0 <= value <= 1
    )


def checkpoint_path(model: str = "general") -> Path:
    from huggingface_hub import snapshot_download

    lock = read_model_lock(model)
    try:
        return Path(
            snapshot_download(
                lock["repo_id"],
                revision=lock["revision"],
                allow_patterns=lock["files"],
                cache_dir=CACHE,
                local_files_only=True,
                token=False,
            )
        )
    except Exception as exc:
        raise RuntimeError(
            f"Run: uv run --locked python scripts/download_model.py --model {model}"
        ) from exc


class LayaProvider:
    def __init__(self, model: str = "general") -> None:
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
        os.environ["USE_TF"] = "0"
        import laya
        import torch

        self.lock = read_model_lock(model)
        if importlib.metadata.version("laya") != self.lock["laya_version"]:
            raise RuntimeError("Laya package differs from model.lock.json; run uv sync --locked")
        torch.set_num_threads(self.lock["threads"])
        torch.manual_seed(0)
        started = time.perf_counter()
        self.path = checkpoint_path(model)
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter("always", RuntimeWarning)
            self.agent = laya.load(
                str(self.path),
                device=self.lock["device"],
                vegaml=False,
                expected_sha256=self.lock["sha256"],
            )
        self.load_warnings = [str(item.message) for item in captured]
        self.load_ms = (time.perf_counter() - started) * 1000
        self.device = str(next(self.agent.model.parameters()).device)
        if self.device != "cpu":
            raise RuntimeError(f"This experiment requires CPU; got {self.device}")
        self.state_token_budget = (
            self.agent.cfg["max_len"] - self.agent.cfg.get("head_max_len", 192) - 8
        )

    def predict(self, state: str, questions: dict) -> dict:
        if not state.strip():
            raise InferenceError("insufficient_data")
        tokens = self.agent.tok.encode(state, add_special_tokens=False)
        if len(tokens) > self.state_token_budget:
            raise InferenceError("input_too_long")
        result = self.agent.predict(state, questions)
        validate_response(result, questions)
        return result

    def metadata(self) -> dict:
        return {
            **self.lock,
            "actual_device": self.device,
            "load_ms": round(self.load_ms, 2),
            "state_token_budget": self.state_token_budget,
            "max_len": self.agent.cfg["max_len"],
            "head_max_len": self.agent.cfg.get("head_max_len", 192),
            "tokenizer_class": type(self.agent.tok).__name__,
            "load_warnings": self.load_warnings,
            "packages": {
                name: importlib.metadata.version(name)
                for name in ("laya", "torch", "transformers", "huggingface-hub", "numpy")
            },
        }


def assess(provider: object, state: str, questions: dict) -> dict:
    """No automatic green: every experimental result is a human-review suggestion."""
    started = time.perf_counter()
    if not state.strip():
        return {
            "suggested_risk": None,
            "review_required": True,
            "status": "review_required",
            "reason": "insufficient_data",
            "latency_ms": 0,
            "raw": None,
        }
    try:
        raw = provider.predict(state, questions)
        validate_response(raw, questions)
        risk = raw["answers"]["risk"]["choice"]
        if risk not in RISKS:
            raise InferenceError("invalid_risk")
        return {
            "suggested_risk": risk,
            "review_required": True,
            "status": "review_required",
            "reason": "uncalibrated_poc",
            "raw": raw,
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        }
    except Exception as exc:
        return {
            "suggested_risk": None,
            "review_required": True,
            "status": "failed",
            "reason": str(exc) if isinstance(exc, InferenceError) else type(exc).__name__,
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
            "raw": None,
        }
