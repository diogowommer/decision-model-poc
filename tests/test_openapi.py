"""Regression: Swagger must offer the JSON body accepted by the actual Laya handler."""

from fastapi.testclient import TestClient
from laya.serve import create_app

from retention_ai.config import DATASET, RISKS
from retention_ai.evaluation import load_cases
from retention_ai.framework import Framework
from retention_ai.inputs import normalize_messages
from retention_ai.openapi import document_systemone


class RecordingRouter:
    def __init__(self):
        self.calls = []

    def predict(self, state, questions, **kwargs):
        self.calls.append({"state": state, "questions": questions, **kwargs})
        return {
            "model": "laya-rl-agent",
            "answers": {
                "risk": {
                    "type": "choice",
                    "choice": "red",
                    "confidence": 0.7,
                    "probabilities": {"green": 0.05, "yellow": 0.05, "orange": 0.1, "red": 0.8},
                },
            },
            "usage": {"input_tokens": 50, "output_tokens": 0, "truncated": False},
        }


def test_swagger_exposes_editable_json_body_and_keeps_authorization(monkeypatch):
    monkeypatch.delenv("LAYA_API_KEY", raising=False)
    app = create_app(router=RecordingRouter())
    app.openapi()  # Prime the cache to ensure documentation invalidates stale schemas.
    document_systemone(app)
    with TestClient(app) as client:
        response = client.get("/openapi.json")
        assert response.status_code == 200
        operation = response.json()["paths"]["/v1/systemone"]["post"]
        assert operation["requestBody"]["required"] is True
        media_type = operation["requestBody"]["content"]["application/json"]
        assert set(media_type["schema"]["required"]) == {"state", "questions"}
        examples = media_type["examples"]
        framework = Framework.load()
        cases = load_cases(DATASET, framework.version)
        assert set(examples) == set(RISKS)
        for color, example in examples.items():
            payload = example["value"]
            assert payload["questions"] == framework.questions()
            assert set(payload["questions"]["risk"]["criteria"]) == set(RISKS)
            case = next(case for case in cases if case.get("demo_color") == color)
            assert payload["state"] == normalize_messages(case["messages"])
        assert any(param["name"] == "authorization" for param in operation["parameters"])
        assert client.get("/docs").status_code == 200


def test_swagger_example_is_forwarded_by_the_real_laya_http_handler(monkeypatch):
    monkeypatch.delenv("LAYA_API_KEY", raising=False)
    router = RecordingRouter()
    app = create_app(router=router)
    document_systemone(app)
    with TestClient(app) as client:
        operation = client.get("/openapi.json").json()["paths"]["/v1/systemone"]["post"]
        payload = operation["requestBody"]["content"]["application/json"]["examples"]["yellow"][
            "value"
        ]
        payload["state"] = "I am happy with my membership and intend to stay."
        response = client.post("/v1/systemone", json=payload)
        assert response.status_code == 200
        assert router.calls == [payload]
        assert response.json()["answers"]["risk"]["choice"] == "red"
        # This test exercises transport, not classification quality (the router is a stub).
        assert (
            client.post("/v1/systemone", json={"questions": payload["questions"]}).status_code
            == 400
        )
