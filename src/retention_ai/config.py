"""Project paths and explicit, versioned experiment configuration."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL_LOCK = ROOT / "model.lock.json"
MODEL_PROFILES = {
    "general": (MODEL_LOCK, "english"),
    "typed-decisions": (ROOT / "model-typed-decisions.lock.json", "typed-decisions"),
}
RULES = ROOT / "rules/traffic-light-v2.md"
DATASET = ROOT / "datasets/synthetic-v2.jsonl"
CACHE = ROOT / ".cache/huggingface"
LOCAL_REPORTS = ROOT / "reports/local"
RISKS = ("green", "yellow", "orange", "red")


def read_model_lock(model: str = "general") -> dict:
    path, api_model = MODEL_PROFILES[model]
    return {**json.loads(path.read_text()), "profile": model, "api_model": api_model}


def model_reports(model: str = "general") -> Path:
    if model not in MODEL_PROFILES:
        raise ValueError(f"Unknown model profile: {model}")
    return LOCAL_REPORTS if model == "general" else LOCAL_REPORTS / model


def add_model_argument(parser) -> None:
    parser.add_argument("--model", choices=MODEL_PROFILES, default="general")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
