"""One local endpoint dispatching explicitly to a pinned Laya checkpoint or Jev."""

import gc
import hmac
import os
import subprocess
import sys
import threading
import time
from contextlib import asynccontextmanager
from typing import Annotated, Any, Literal

import httpx
from fastapi import FastAPI, Header, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool

from retention_ai.config import ROOT, read_model_lock
from retention_ai.model import InferenceError, LayaProvider, checkpoint_path, validate_response
from retention_ai.openapi import document_systemone

JEV_MODEL = "jev-1.14.0"
MODELS = ("english", "typed-decisions", JEV_MODEL)
LOCAL_PROFILES = {"english": "general", "typed-decisions": "typed-decisions"}
JEV_URL = "https://api.typesafe.ai/v1/systemone"
ModelName = Literal["english", "typed-decisions", "jev-1.14.0"]


class DecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model: ModelName = "english"
    state: str | dict | list
    questions: dict[str, dict[str, Any]] = Field(min_length=1, max_length=64)


def check_questions(questions: dict) -> None:
    for name, question in questions.items():
        kind = question.get("type")
        if kind not in {"choice", "score", "noul"}:
            raise ValueError(f"Unsupported question type: {name}")
        if not isinstance(question.get("instructions"), (str, dict, list)):
            raise ValueError(f"Question requires instructions: {name}")
        criteria = question.get("criteria")
        if kind in {"choice", "score"} and (
            not isinstance(criteria, dict | list) or len(criteria) < 2
        ):
            raise ValueError(f"Question requires at least two criteria: {name}")
        if kind == "score" and not isinstance(criteria, list):
            raise ValueError(f"Score requires ordered criteria: {name}")


class LocalModelPool:
    """Keep one checkpoint resident; switching models is serialized and explicit."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.status_lock = threading.Lock()
        self.model = None
        self.provider = None

    def status(self) -> dict:
        # Health checks must neither race a switch nor wait for a model download.
        with self.status_lock:
            return {
                "loaded": [self.model] if self.model else [],
                "revisions": {self.model: self.provider.lock["revision"]} if self.model else {},
            }

    def predict(self, model: str, state: str | dict | list, questions: dict) -> dict:
        with self.lock:
            if model != self.model:
                with self.status_lock:
                    self.provider = None
                    self.model = None
                gc.collect()
                profile = LOCAL_PROFILES[model]
                pinned = read_model_lock(profile)
                try:
                    directory = checkpoint_path(profile)
                    available = all((directory / name).is_file() for name in pinned["files"])
                except RuntimeError:
                    available = False
                if not available:
                    # Download in a clean child environment: local inference deliberately
                    # disables Hub access process-wide. No token or customer text is passed.
                    env = {**os.environ, "HF_HUB_OFFLINE": "0"}
                    subprocess.run(
                        [
                            sys.executable,
                            str(ROOT / "scripts/download_model.py"),
                            "--model",
                            profile,
                        ],
                        env=env,
                        cwd=ROOT,
                        check=True,
                    )
                provider = LayaProvider(profile)
                with self.status_lock:
                    self.provider = provider
                    self.model = model
            # Serialize structured input for the adapter's conservative token-budget check.
            if not isinstance(state, str):
                from laya.common import serialize_state

                state = serialize_state(state)
            result = self.provider.predict(state, questions)
            return {
                **result,
                "model": model,
                "routing": {
                    "model": model,
                    "provider": "laya",
                    "repo": self.provider.lock["repo_id"],
                    "revision": self.provider.lock["revision"],
                },
            }


async def call_jev(client: httpx.AsyncClient, payload: dict) -> dict:
    key = os.environ.get("TYPESAFE_API_KEY", "").strip()
    if not key:
        raise HTTPException(
            503,
            detail={
                "code": "jev_not_configured",
                "message": "Set TYPESAFE_API_KEY in .env and restart.",
            },
        )
    try:
        response = await client.post(
            JEV_URL,
            json=payload,
            headers={
                "Authorization": f"Bearer {key}",
            },
        )
    except httpx.TimeoutException:
        raise HTTPException(504, detail={"code": "jev_timeout"}) from None
    except httpx.HTTPError:
        raise HTTPException(502, detail={"code": "jev_unavailable"}) from None
    if response.status_code == 429:
        raise HTTPException(429, detail={"code": "jev_rate_limited"})
    if response.status_code == 402:
        raise HTTPException(503, detail={"code": "jev_credits_required"})
    if response.status_code in (401, 403):
        raise HTTPException(502, detail={"code": "jev_authentication_failed"})
    if not response.is_success:
        raise HTTPException(
            502,
            detail={
                "code": "jev_upstream_error",
                "upstream_status": response.status_code,
            },
        )
    try:
        result = response.json()
        # Jev does not report Laya's truncation diagnostics. Do not invent them.
        validate_response(result, payload["questions"], require_truncation=False)
        for field in ("input_tokens", "output_tokens"):
            count = result["usage"][field]
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise ValueError("Invalid usage")
        if result.get("model") != JEV_MODEL:
            raise ValueError("Unexpected Jev version")
    except (ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(502, detail={"code": "jev_invalid_response"}) from None
    return {**result, "routing": {"model": JEV_MODEL, "provider": "typesafe"}}


def create_gateway(*, local_predict=None, jev_transport=None) -> FastAPI:
    pool = LocalModelPool()
    predict = local_predict or pool.predict

    @asynccontextmanager
    async def lifespan(app):
        async with httpx.AsyncClient(
            timeout=60,
            trust_env=False,
            transport=jev_transport,
        ) as client:
            app.state.jev_client = client
            yield

    app = FastAPI(title="VIP Traffic Light — English / Typed Decisions / Jev", lifespan=lifespan)

    def authorize(authorization: str | None) -> None:
        key = os.environ.get("LAYA_API_KEY")
        if key and not hmac.compare_digest(
            (authorization or "").encode(),
            f"Bearer {key}".encode(),
        ):
            raise HTTPException(401, detail="invalid or missing bearer token")

    @app.get("/health")
    def health(authorization: str | None = Header(default=None)):
        authorize(authorization)
        return {
            "status": "ok",
            "models": list(MODELS),
            **pool.status(),
            "available_revisions": {
                read_model_lock(profile)["api_model"]: read_model_lock(profile)["revision"]
                for profile in LOCAL_PROFILES.values()
            },
            "jev_configured": bool(os.environ.get("TYPESAFE_API_KEY", "").strip()),
        }

    @app.post("/v1/systemone")
    async def systemone(
        body: DecisionRequest,
        request: Request,
        model: Annotated[
            ModelName,
            Query(
                description="Select the provider. When supplied, this overrides model in the body.",
            ),
        ] = "english",
        authorization: str | None = Header(default=None),
    ):
        authorize(authorization)
        selected_model = model if "model" in request.query_params else body.model
        try:
            check_questions(body.questions)
        except ValueError as exc:
            raise HTTPException(422, detail=str(exc)) from None
        if not body.state or (isinstance(body.state, str) and not body.state.strip()):
            raise HTTPException(422, detail="state must contain evidence")
        start = time.perf_counter()
        if selected_model == JEV_MODEL:
            upstream_payload = {**body.model_dump(), "model": selected_model}
            result = await call_jev(app.state.jev_client, upstream_payload)
        else:
            try:
                result = await run_in_threadpool(
                    predict, selected_model, body.state, body.questions
                )
            except InferenceError as exc:
                raise HTTPException(422, detail=str(exc)) from None
            except Exception:
                raise HTTPException(503, detail="local_model_unavailable") from None
        result["timing"] = {"total_ms": round((time.perf_counter() - start) * 1000, 2)}
        result["review_required"] = True
        return result

    document_systemone(app, "english", models=list(MODELS), model_query=True)
    return app
