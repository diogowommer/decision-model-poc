"""Download only the pinned classic checkpoint; never download Hub Python code."""

import argparse
from pathlib import Path

from huggingface_hub import snapshot_download

from retention_ai.config import (
    CACHE,
    add_model_argument,
    model_reports,
    read_model_lock,
    sha256_file,
    write_json,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_model_argument(parser)
    args = parser.parse_args()
    lock = read_model_lock(args.model)
    directory = Path(
        snapshot_download(
            repo_id=lock["repo_id"],
            revision=lock["revision"],
            allow_patterns=lock["files"],
            cache_dir=CACHE,
            token=False,
        )
    )
    manifest = {
        **lock,
        "artifacts": {
            name: {
                "sha256": sha256_file(directory / name),
                "bytes": (directory / name).stat().st_size,
            }
            for name in lock["files"]
        },
    }
    for name, expected in lock["sha256"].items():
        if manifest["artifacts"][name]["sha256"] != expected:
            raise RuntimeError(f"Checksum mismatch: {name}")
    output = model_reports(args.model) / "model-manifest.json"
    write_json(output, manifest)
    print(f"Checkpoint pinned: {lock['repo_id']} @ {lock['revision']}")
    print(f"Cache: {directory}")
    print(f"Bytes: {sum(item['bytes'] for item in manifest['artifacts'].values()):,}")
    print(f"Manifest: {output}")


if __name__ == "__main__":
    main()
