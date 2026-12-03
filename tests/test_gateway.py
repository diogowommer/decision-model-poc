"""One endpoint must select providers explicitly and fail without silent fallback."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from retention_ai.gateway import JEV_MODEL, JEV_URL, MODELS, LocalModelPool, create_gateway


@pytest.fixture(autouse=True)
def clean_keys(monkeypatch):
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)
    monkeypatch.delenv("LAYA_API_KEY", raising=False)


def payload(model="english"):
    return {
        "model": model,
        "state": "I am happy and will renew.",
        "questions": {
            "risk": {
                "type": "choice",
                "instructions": "Classify risk.",
                "criteria": {
                    "green": "satisfied",
                    "yellow": "mild",
                    "orange": "substantial",
                    "red": "leaving",
                },
            }
        },
    }


def answer(model="english"):
    return {
        "model": model,
        "answers": {
            "risk": {
                "type": "choice",
                "choice": "green",
                "confidence": 0.7,
                "probabilities": {"green": 0.8, "yellow": 0.1, "orange": 0.05, "red": 0.05},
            }
        },
        "usage": {"input_tokens": 100, "output_tokens": 10},
    }


def test_both_local_models_use_the_same_endpoint():
    calls = []

    def predict(model, state, questions):
        calls.append((model, state, questions))
        return answer(model)

    with TestClient(create_gateway(local_predict=predict)) as client:
        for model in ("english", "typed-decisions"):
            response = client.post("/v1/systemone", json=payload(model))
            assert response.status_code == 200
            assert response.json()["model"] == model
            assert response.json()["review_required"] is True
            assert response.json()["timing"]["total_ms"] >= 0
        assert [call[0] for call in calls] == ["english", "typed-decisions"]
        operation = client.get("/openapi.json").json()["paths"]["/v1/systemone"]["post"]
        media = operation["requestBody"]["content"]["application/json"]
        assert media["schema"]["properties"]["model"]["enum"] == list(MODELS)
        assert len(media["examples"]) == 4
        query = next(p for p in operation["parameters"] if p["name"] == "model")
        assert query["in"] == "query"
        assert query["schema"]["enum"] == list(MODELS)
        assert query["schema"]["default"] == "english"
        assert all("model" not in ex["value"] for ex in media["examples"].values())
        assert client.get("/docs").status_code == 200


def test_jev_sends_server_key_and_keeps_provider_usage(monkeypatch):
    monkeypatch.setenv("TYPESAFE_API_KEY", "test-secret")
    calls = []

    def upstream(request):
        assert str(request.url) == JEV_URL
        assert request.headers["authorization"] == "Bearer test-secret"
        calls.append(json.loads(request.content))
        return httpx.Response(200, json=answer(JEV_MODEL))

    def never_local(*args):
        raise AssertionError("Jev requests must not use a local fallback")

    with TestClient(
        create_gateway(
            local_predict=never_local,
            jev_transport=httpx.MockTransport(upstream),
        )
    ) as client:
        response = client.post("/v1/systemone", json=payload(JEV_MODEL))
        assert response.status_code == 200
        assert calls == [payload(JEV_MODEL)]
        assert response.json()["usage"] == {"input_tokens": 100, "output_tokens": 10}
        assert response.json()["routing"]["provider"] == "typesafe"
        assert "test-secret" not in response.text


@pytest.mark.parametrize("selected", ["english", "typed-decisions"])
def test_query_selector_overrides_body_and_allows_body_without_model(selected):
    calls = []

    def predict(model, state, questions):
        calls.append(model)
        return answer(model)

    with TestClient(create_gateway(local_predict=predict)) as client:
        body = payload("typed-decisions" if selected == "english" else "english")
        response = client.post(f"/v1/systemone?model={selected}", json=body)
        assert response.status_code == 200
        assert response.json()["model"] == selected
        del body["model"]
        assert client.post(f"/v1/systemone?model={selected}", json=body).status_code == 200
    assert calls == [selected, selected]


def test_jev_query_selector_updates_the_forwarded_model(monkeypatch):
    monkeypatch.setenv("TYPESAFE_API_KEY", "test-secret")
    calls = []

    def upstream(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200, json=answer(JEV_MODEL))

    with TestClient(create_gateway(jev_transport=httpx.MockTransport(upstream))) as client:
        response = client.post(f"/v1/systemone?model={JEV_MODEL}", json=payload("english"))
        assert response.status_code == 200
        assert response.json()["model"] == JEV_MODEL
    assert calls == [payload(JEV_MODEL)]


def test_invalid_query_model_is_rejected_without_calling_a_provider():
    def never(*args):
        raise AssertionError("Invalid query must not reach a provider")

    with TestClient(create_gateway(local_predict=never)) as client:
        assert client.post("/v1/systemone?model=unknown", json=payload()).status_code == 422


def test_missing_jev_key_keeps_local_models_available():
    with TestClient(create_gateway(local_predict=lambda *args: answer())) as client:
        response = client.post("/v1/systemone", json=payload(JEV_MODEL))
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "jev_not_configured"
        assert client.post("/v1/systemone", json=payload()).status_code == 200
        assert client.get("/health").json()["jev_configured"] is False


@pytest.mark.parametrize(
    "status,expected,code",
    [
        (401, 502, "jev_authentication_failed"),
        (403, 502, "jev_authentication_failed"),
        (402, 503, "jev_credits_required"),
        (429, 429, "jev_rate_limited"),
        (500, 502, "jev_upstream_error"),
    ],
)
def test_jev_errors_are_sanitized(monkeypatch, status, expected, code):
    monkeypatch.setenv("TYPESAFE_API_KEY", "test-secret")
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            status,
            json={"detail": "private upstream details"},
        )
    )
    with TestClient(create_gateway(jev_transport=transport)) as client:
        response = client.post("/v1/systemone", json=payload(JEV_MODEL))
        assert response.status_code == expected
        assert response.json()["detail"]["code"] == code
        assert "private upstream details" not in response.text
        assert "test-secret" not in response.text


def test_jev_timeout_does_not_trigger_fallback(monkeypatch):
    monkeypatch.setenv("TYPESAFE_API_KEY", "test-secret")

    def timeout(request):
        raise httpx.ReadTimeout("secret diagnostics", request=request)

    with TestClient(create_gateway(jev_transport=httpx.MockTransport(timeout))) as client:
        response = client.post("/v1/systemone", json=payload(JEV_MODEL))
        assert response.status_code == 504
        assert response.json()["detail"]["code"] == "jev_timeout"


@pytest.mark.parametrize("invalid", [{}, answer("unexpected-model"), {"model": JEV_MODEL}])
def test_bad_jev_responses_are_rejected(monkeypatch, invalid):
    monkeypatch.setenv("TYPESAFE_API_KEY", "test-secret")
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=invalid))
    with TestClient(create_gateway(jev_transport=transport)) as client:
        response = client.post("/v1/systemone", json=payload(JEV_MODEL))
        assert response.status_code == 502
        assert response.json()["detail"]["code"] == "jev_invalid_response"


def test_local_failures_are_not_classified_as_green():
    def fail(*args):
        raise RuntimeError("private paths and input")

    with TestClient(create_gateway(local_predict=fail)) as client:
        response = client.post("/v1/systemone", json=payload())
        assert response.status_code == 503
        assert "answers" not in response.json()
        assert "private paths" not in response.text


def test_auth_unknown_model_and_invalid_question():
    with TestClient(create_gateway()) as client:
        assert client.post("/v1/systemone", json=payload("multilingual")).status_code == 422
        invalid = payload()
        invalid["questions"]["risk"]["criteria"] = {}
        assert client.post("/v1/systemone", json=invalid).status_code == 422
        assert client.post("/v1/systemone", json={"model": "english"}).status_code == 422


def test_local_auth_is_separate_from_jev_key(monkeypatch):
    monkeypatch.setenv("LAYA_API_KEY", "local-token")
    with TestClient(create_gateway(local_predict=lambda *args: answer())) as client:
        assert client.post("/v1/systemone", json=payload()).status_code == 401
        assert (
            client.post(
                "/v1/systemone",
                json=payload(),
                headers={
                    "Authorization": "Bearer local-token",
                },
            ).status_code
            == 200
        )


def test_local_model_pool_reuses_and_switches_without_unpinned_downloads(monkeypatch, tmp_path):
    from retention_ai import gateway

    (tmp_path / "weights").touch()
    monkeypatch.setattr(gateway, "checkpoint_path", lambda profile: tmp_path)
    monkeypatch.setattr(gateway, "read_model_lock", lambda profile: {"files": ["weights"]})
    built = []

    class FakeProvider:
        def __init__(self, profile):
            built.append(profile)
            self.lock = {"repo_id": profile, "revision": "pinned"}

        def predict(self, state, questions):
            return answer()

    monkeypatch.setattr(gateway, "LayaProvider", FakeProvider)
    pool = LocalModelPool()
    for model in ("english", "english", "typed-decisions", "english"):
        result = pool.predict(model, "synthetic", payload()["questions"])
        assert result["routing"]["revision"] == "pinned"
    assert built == ["general", "typed-decisions", "general"]


def test_missing_local_cache_downloads_only_the_selected_profile(monkeypatch):
    from retention_ai import gateway

    def missing(profile):
        raise RuntimeError("cache missing")

    calls = []
    monkeypatch.setattr(gateway, "checkpoint_path", missing)
    monkeypatch.setattr(
        gateway.subprocess, "run", lambda command, **kw: calls.append((command, kw))
    )

    class FakeProvider:
        def __init__(self, profile):
            self.lock = {"repo_id": profile, "revision": "pinned"}

        def predict(self, *args):
            return answer()

    monkeypatch.setattr(gateway, "LayaProvider", FakeProvider)
    pool = LocalModelPool()
    pool.predict("typed-decisions", "synthetic", payload()["questions"])
    assert len(calls) == 1
    command, options = calls[0]
    assert command[-2:] == ["--model", "typed-decisions"]
    assert options["env"]["HF_HUB_OFFLINE"] == "0"
    assert options["check"] is True


def test_health_snapshot_during_model_loading_is_nonblocking(monkeypatch, tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from retention_ai import gateway

    (tmp_path / "weights").touch()
    monkeypatch.setattr(gateway, "checkpoint_path", lambda profile: tmp_path)
    monkeypatch.setattr(gateway, "read_model_lock", lambda profile: {"files": ["weights"]})
    loading, release = Event(), Event()

    class SlowProvider:
        def __init__(self, profile):
            loading.set()
            assert release.wait(5)
            self.lock = {"repo_id": profile, "revision": "pinned"}

        def predict(self, *args):
            return answer()

    monkeypatch.setattr(gateway, "LayaProvider", SlowProvider)
    pool = LocalModelPool()
    with ThreadPoolExecutor() as executor:
        task = executor.submit(pool.predict, "english", "synthetic", payload()["questions"])
        try:
            assert loading.wait(5)
            assert pool.status() == {"loaded": [], "revisions": {}}
        finally:
            release.set()
        task.result(timeout=5)
    assert pool.status() == {"loaded": ["english"], "revisions": {"english": "pinned"}}
