"""Profiles must isolate pinned artifacts, routing names and outputs."""

import pytest
from fastapi.testclient import TestClient
from laya.serve import create_app

from retention_ai.config import LOCAL_REPORTS, model_reports, read_model_lock
from retention_ai.openapi import document_systemone


def test_typed_decisions_is_a_different_pinned_checkpoint():
    general = read_model_lock()
    typed = read_model_lock("typed-decisions")
    assert general["repo_id"] == "convaiinnovations/laya"
    assert general["api_model"] == "english"
    assert typed["repo_id"] == "convaiinnovations/laya-typed-decisions"
    assert typed["api_model"] == "typed-decisions"
    assert typed["revision"] != general["revision"]
    assert typed["sha256"]["model.safetensors"] != general["sha256"]["model.safetensors"]


def test_profile_outputs_do_not_overwrite_the_general_experiment():
    assert model_reports() == LOCAL_REPORTS
    assert model_reports("typed-decisions") == LOCAL_REPORTS / "typed-decisions"
    with pytest.raises(ValueError):
        model_reports("unknown")


def test_unknown_model_profile_is_rejected():
    with pytest.raises(KeyError):
        read_model_lock("unknown")


def test_typed_swagger_exposes_the_actual_selected_model(monkeypatch):
    monkeypatch.delenv("LAYA_API_KEY", raising=False)
    app = create_app(router=object())
    document_systemone(app, "typed-decisions")
    with TestClient(app) as client:
        operation = client.get("/openapi.json").json()["paths"]["/v1/systemone"]["post"]
        media = operation["requestBody"]["content"]["application/json"]
        assert media["schema"]["properties"]["model"]["enum"] == ["typed-decisions"]
        for example in media["examples"].values():
            assert example["value"]["model"] == "typed-decisions"
            assert set(example["value"]["questions"]["risk"]["criteria"]) == {
                "green",
                "yellow",
                "orange",
                "red",
            }
