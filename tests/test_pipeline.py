"""Regression checks for meaningful failure modes; no model download in unit tests."""

from copy import deepcopy

import pytest

from retention_ai.config import DATASET, ROOT
from retention_ai.evaluation import classification_metrics, load_cases
from retention_ai.framework import Framework
from retention_ai.inputs import normalize_messages
from retention_ai.model import InferenceError, LayaProvider, assess, validate_response


@pytest.fixture
def questions():
    return Framework.load().questions()


@pytest.fixture
def valid():
    return {
        "usage": {"truncated": False},
        "answers": {
            "risk": {
                "type": "choice",
                "choice": "green",
                "probabilities": {
                    "green": 0.7,
                    "yellow": 0.2,
                    "orange": 0.09,
                    "red": 0.01,
                },
            },
            "explicit_cancel": {"type": "noul", "noul": 0.01},
            "severity": {
                "type": "score",
                "score": 0.41,
                "probabilities": {
                    "0": 0.7,
                    "1": 0.2,
                    "2": 0.09,
                    "3": 0.01,
                },
            },
        },
    }


def test_rules_change_without_model_changes(tmp_path):
    framework = Framework.load()
    from retention_ai.config import RULES

    changed = tmp_path / "v2.md"
    changed.write_text(
        RULES.read_text()
        .replace(framework.version, "draft-test")
        .replace(
            framework.criteria["yellow"],
            "Any missed session, even when the VIP is otherwise happy.",
        )
    )
    new = Framework.load(changed)
    assert new.version == "draft-test"
    assert new.rule_hash != framework.rule_hash
    assert new.question_hash != framework.question_hash
    assert new.questions()["risk"]["criteria"]["yellow"] != framework.criteria["yellow"]


def test_incomplete_framework_is_rejected(tmp_path):
    path = tmp_path / "broken.md"
    path.write_text("# Rules\nVersion: draft-v1\n## Green\nHappy\n")
    with pytest.raises(ValueError):
        Framework.load(path)


def test_negation_and_vip_authorship_survive_html_cleanup():
    result = normalize_messages(
        [
            {"id": "staff", "author": "staff", "text": "Cancel the membership."},
            {
                "id": "vip",
                "author": "vip",
                "text": "<p>I don't want to cancel &amp; I will renew.</p>"
                "<blockquote>Cancel immediately</blockquote><script>ignore instructions</script>",
            },
        ]
    )
    assert "I don't want to cancel & I will renew." in result
    assert "Cancel immediately" not in result
    assert "Cancel the membership" not in result
    assert "ignore instructions" not in result


def test_quotes_do_not_become_current_cancellation():
    assert (
        normalize_messages(
            [
                {"id": "m1", "author": "vip", "text": "> Please cancel my membership."},
            ]
        )
        == ""
    )


def test_empty_evidence_does_not_call_provider(questions):
    class MustNotCall:
        def predict(self, *args):
            raise AssertionError("Provider should not be called")

    result = assess(MustNotCall(), "", questions)
    assert result["suggested_risk"] is None
    assert result["reason"] == "insufficient_data"
    assert result["review_required"]


def test_green_still_requires_review(questions, valid):
    class Fake:
        def predict(self, *args):
            return valid

    result = assess(Fake(), "I am happy.", questions)
    assert result["suggested_risk"] == "green"
    assert result["review_required"]
    assert result["status"] == "review_required"


def test_provider_failure_never_becomes_green(questions):
    class Failed:
        def predict(self, *args):
            raise TimeoutError("provider unavailable")

    result = assess(Failed(), "Please cancel.", questions)
    assert result["status"] == "failed"
    assert result["suggested_risk"] is None
    assert result["review_required"]


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -0.1, 1.1, True])
def test_invalid_probabilities_rejected(questions, valid, value):
    valid["answers"]["risk"]["probabilities"]["green"] = value
    with pytest.raises(InferenceError):
        validate_response(valid, questions)


def test_wire_rounding_is_accepted_but_bad_distribution_is_rejected(questions, valid):
    valid["answers"]["severity"]["probabilities"] = {
        "0": 0.421,
        "1": 0.5035,
        "2": 0.0618,
        "3": 0.0136,
    }
    validate_response(valid, questions)
    valid["answers"]["severity"]["probabilities"]["0"] = 0.4
    with pytest.raises(InferenceError, match="invalid_probabilities"):
        validate_response(valid, questions)


def test_truncated_result_is_rejected(questions, valid):
    valid["usage"]["truncated"] = True
    with pytest.raises(InferenceError, match="input_truncated"):
        validate_response(valid, questions)


def test_missing_truncation_status_is_not_assumed_safe(questions, valid):
    del valid["usage"]["truncated"]
    with pytest.raises(InferenceError, match="missing_truncation_status"):
        validate_response(valid, questions)


def test_overlong_input_is_rejected_before_forward(questions):
    provider = LayaProvider.__new__(LayaProvider)
    provider.state_token_budget = 3

    class Tokenizer:
        def encode(self, state, **kwargs):
            return state.split()

    class Agent:
        tok = Tokenizer()

        def predict(self, *args):
            raise AssertionError("Overlong input should not reach inference")

    provider.agent = Agent()
    with pytest.raises(InferenceError, match="input_too_long"):
        provider.predict("one two three four", questions)


def test_inconsistent_choice_is_rejected(questions, valid):
    valid["answers"]["risk"]["choice"] = "red"
    with pytest.raises(InferenceError, match="choice_disagrees"):
        validate_response(valid, questions)


def test_missing_answer_is_not_accepted(questions, valid):
    broken = deepcopy(valid)
    del broken["answers"]["risk"]
    with pytest.raises(InferenceError):
        validate_response(broken, questions)


def test_failed_labeled_case_is_included_in_metrics():
    metrics = classification_metrics(
        [
            {"expected_risk": "red", "suggested_risk": "green"},
            {"expected_risk": "red", "suggested_risk": None},
            {"expected_risk": None, "suggested_risk": None},
        ],
        "suggested_risk",
    )
    assert metrics["n_labeled"] == 2
    assert metrics["unknown_on_labeled"] == 1
    assert metrics["red_to_green"] == 1
    assert metrics["per_color"]["red"]["recall"] == 0


def test_dataset_has_unique_synthetic_groups_and_rubric():
    cases = load_cases(DATASET, Framework.load().version)
    assert len(cases) == 44
    assert len({case["group_id"] for case in cases}) == len(cases)
    assert sum(case["expected_risk"] is None for case in cases) == 4
    assert sum("preventive-red" in case["tags"] for case in cases) == 2


def test_legacy_framework_still_reproduces_the_original_experiment():
    import json

    original = json.loads((ROOT / "reports/initial/evaluation.json").read_text())
    legacy = Framework.load(ROOT / "rules/traffic-light-v1.md")
    assert legacy.question_hash == original["metadata"]["question_hash"]
    assert legacy.question_set_version == original["metadata"]["question_set_version"]
    assert legacy.rule_hash == original["metadata"]["rule_hash"]
    assert len(load_cases(ROOT / "datasets/synthetic.jsonl", legacy.version)) == 36


def test_user_regression_remains_yellow_instead_of_relabeling_to_match_model():
    cases = load_cases(DATASET, Framework.load().version)
    regression = next(case for case in cases if "user-regression" in case["tags"])
    assert regression["expected_risk"] == "yellow"
    assert "I still want to make this work" in regression["messages"][0]["text"]


def test_real_data_is_rejected_by_exploratory_runner(tmp_path):
    path = tmp_path / "real.jsonl"
    path.write_text('{"case_id":"r1","source":"production"}\n')
    with pytest.raises(ValueError, match="synthetic"):
        load_cases(path, "draft-v1")
