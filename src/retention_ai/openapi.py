"""Document the JSON that laya-serve reads directly from Request."""

from fastapi import FastAPI
from fastapi.routing import APIRoute

from retention_ai.config import DATASET, RISKS
from retention_ai.evaluation import load_cases
from retention_ai.framework import Framework
from retention_ai.inputs import normalize_messages


def systemone_examples(framework: Framework, api_model: str = "english") -> dict:
    """Use the same versioned questions and normalized fixtures as the CLI evaluation."""
    examples = {}
    for case in load_cases(DATASET, framework.version):
        if color := case.get("demo_color"):
            if color not in RISKS or color in examples or case["expected_risk"] != color:
                raise ValueError("Swagger demos need one correctly labeled fixture per color")
            examples[color] = {
                "summary": f"{color.title()} — {framework.version} (provisional expected label)",
                "value": {
                    "model": api_model,
                    "state": normalize_messages(case["messages"]),
                    "questions": framework.questions(),
                },
            }
    if set(examples) != set(RISKS):
        raise ValueError("Dataset needs one Swagger demo for each of the four colors")
    return examples


def document_systemone(
    app: FastAPI,
    api_model: str = "english",
    *,
    models=None,
    model_query: bool = False,
) -> None:
    """Attach OpenAPI metadata without changing Laya's request parsing or limits."""
    framework = Framework.load()
    models = models or [api_model]
    examples = systemone_examples(framework, api_model)
    if model_query:
        examples = {
            color: {
                **example,
                "value": {key: value for key, value in example["value"].items() if key != "model"},
            }
            for color, example in examples.items()
        }
    elif len(models) > 1:
        examples = {
            f"{model}-{color}": {
                **example,
                "summary": f"{model}: {example['summary']}",
                "value": {**example["value"], "model": model},
            }
            for model in models
            for color, example in systemone_examples(framework, model).items()
        }
    question_schema = {
        "type": "object",
        "required": ["type", "instructions"],
        "properties": {
            "type": {"type": "string", "enum": ["choice", "score", "noul"]},
            "instructions": {
                "description": "Question or structured instructions for the model.",
                "anyOf": [{"type": "string"}, {"type": "object"}, {"type": "array", "items": {}}],
            },
            "criteria": {
                "description": (
                    "Choice: option names mapped to descriptions. Score: ordered levels. "
                    "Noul: optional false/true criteria."
                ),
                "anyOf": [
                    {"type": "object", "additionalProperties": True},
                    {"type": "array", "items": {}},
                ],
            },
        },
        "additionalProperties": True,
    }
    request_body = {
        "required": True,
        "content": {
            "application/json": {
                "schema": {
                    "type": "object",
                    "required": ["state", "questions"],
                    "properties": {
                        "model": {"type": "string", "enum": models, "default": api_model},
                        "state": {
                            "description": "Text, structured data or conversation to evaluate.",
                            "anyOf": [
                                {"type": "string"},
                                {"type": "object", "additionalProperties": True},
                                {"type": "array", "items": {}},
                            ],
                        },
                        "questions": {"type": "object", "additionalProperties": question_schema},
                    },
                    "additionalProperties": True,
                },
                "examples": examples,
            },
        },
    }
    if model_query:
        request_body["content"]["application/json"]["schema"]["properties"]["model"].update(
            {
                "deprecated": True,
                "description": "Legacy body selector. The model query parameter takes precedence.",
            }
        )
    for route in app.routes:
        if (
            isinstance(route, APIRoute)
            and route.path == "/v1/systemone"
            and "POST" in route.methods
        ):
            route.openapi_extra = {**(route.openapi_extra or {}), "requestBody": request_body}
            selector = "the model query dropdown" if model_query else "model"
            route.description = (
                f"Select the provider using {selector}: "
                f"{', '.join(models)}. "
                "Edit the synthetic message in state and the criteria in questions. "
                f"The four-color examples use the same {framework.version} Markdown rubric, "
                "typed questions and synthetic fixtures as the evaluation runner. "
                "Color boundaries are provisional, not business-approved policy."
            )
            # FastAPI caches the schema after the first call to app.openapi().
            app.openapi_schema = None
            return
    raise RuntimeError("The Laya POST /v1/systemone route was not found")
