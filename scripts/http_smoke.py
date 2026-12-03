"""Exercise a running server over real HTTP and save its actual response."""

import argparse
from datetime import UTC, datetime
from pathlib import Path

import httpx

from retention_ai.config import add_model_argument, model_reports, read_model_lock, write_json
from retention_ai.framework import Framework
from retention_ai.model import validate_response


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_model_argument(parser)
    parser.add_argument("--url", default=None)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    args.output = args.output or model_reports(args.model) / "http-smoke.json"
    args.url = args.url or "http://127.0.0.1:8000"
    lock = read_model_lock(args.model)
    framework = Framework.load()
    payload = {
        "model": lock["api_model"],
        "state": "Please cancel my membership at the end of this month.",
        "questions": framework.questions(),
    }
    with httpx.Client(base_url=args.url, timeout=60, trust_env=False) as client:
        health_response = client.get("/health")
        health_response.raise_for_status()
        health = health_response.json()
        versions = health.get("available_revisions", health.get("revisions", {}))
        if versions.get(lock["api_model"]) != lock["revision"]:
            raise RuntimeError("Server is not running the selected pinned checkpoint")
        response = client.post("/v1/systemone", json=payload)
        response.raise_for_status()
        raw = response.json()
        validate_response(raw, payload["questions"])
        health_response = client.get("/health")
        health_response.raise_for_status()
        if health_response.json().get("revisions", {}).get(lock["api_model"]) != lock["revision"]:
            raise RuntimeError("Loaded checkpoint differs from the selected pinned revision")
        malformed = client.post(
            "/v1/systemone",
            json={
                **payload,
                "questions": {"risk": {"type": "choice", "criteria": {}}},
            },
        )
        if malformed.status_code not in (400, 422):
            raise RuntimeError(f"Invalid question was not rejected: {malformed.status_code}")
        wrong_model = client.post("/v1/systemone", json={**payload, "model": "multilingual"})
        if wrong_model.status_code != 422:
            raise RuntimeError(f"Unpinned checkpoint was not rejected: {wrong_model.status_code}")
        report = {
            "executed_at": datetime.now(UTC).isoformat(),
            "source": "synthetic",
            "model_lock": lock,
            "health": health_response.json(),
            "request": payload,
            "response": raw,
            "status_code": response.status_code,
            "latency_ms": round(response.elapsed.total_seconds() * 1000, 2),
            "malformed_status": malformed.status_code,
            "unpinned_model_status": wrong_model.status_code,
            "note": "Raw inference transport only; human review and actions belong to the caller.",
        }
    write_json(args.output, report)
    print(
        f"HTTP {response.status_code}; choice={raw['answers']['risk']['choice']}; "
        f"latency={report['latency_ms']} ms"
    )
    print(
        f"Invalid question: HTTP {malformed.status_code}; "
        f"unpinned checkpoint: HTTP {wrong_model.status_code}"
    )
    print(f"Evidence: {args.output}")


if __name__ == "__main__":
    main()
