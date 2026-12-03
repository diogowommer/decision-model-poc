"""Real local Choice, Score and Noul inference on a synthetic cancellation."""

import argparse
import json

from retention_ai.config import add_model_argument, model_reports, write_json
from retention_ai.framework import Framework
from retention_ai.model import LayaProvider, assess


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_model_argument(parser)
    args = parser.parse_args()
    framework = Framework.load()
    provider = LayaProvider(args.model)
    state = "VIP message m1: Please cancel my membership at the end of this month."
    result = assess(provider, state, framework.questions())
    report = {
        "source": "synthetic",
        "metadata": provider.metadata(),
        "rule_version": framework.version,
        "rule_hash": framework.rule_hash,
        "question_hash": framework.question_hash,
        "request": {"state": state, "questions": framework.questions()},
        "result": result,
    }
    write_json(model_reports(args.model) / "smoke.json", report)
    print(json.dumps(report, indent=2))
    if result["status"] == "failed" or result["raw"] is None:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
