"""Start the actual Jev-compatible Laya server on loopback only."""

import argparse

import uvicorn
from dotenv import load_dotenv

from retention_ai.config import MODEL_PROFILES, ROOT
from retention_ai.http_server import create_app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=["all", *MODEL_PROFILES], default="all")
    parser.add_argument("--port", type=int, default=None)
    args = parser.parse_args()
    load_dotenv(ROOT / ".env", override=False)
    port = args.port or 8000
    uvicorn.run(create_app(args.model), host="127.0.0.1", port=port, access_log=False)


if __name__ == "__main__":
    main()
