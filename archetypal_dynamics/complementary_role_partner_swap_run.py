"""Run the prespecified partner-swap cohort and write its audit records."""

import argparse
import gzip
import hashlib
import json
import platform
from pathlib import Path

import numpy as np

from archetypal_dynamics.complementary_role_partner_swap import simulate_blocks, summarize_blocks

STUDY = Path("experiments/complementary-role-partner-swap")
ORIGINAL = Path("experiments/complementary-role-specialization/config.json")
SOURCES = tuple(Path("archetypal_dynamics") / name for name in (
    "complementary_roles.py", "complementary_role_partner_swap.py",
    "complementary_role_partner_swap_run.py",
))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    config_file = STUDY / "config.json"
    config = json.loads(config_file.read_text())
    original = json.loads(ORIGINAL.read_text())

    arguments.out.mkdir(parents=True, exist_ok=False)
    inputs = (config_file, STUDY / "protocol.md", ORIGINAL, Path("uv.lock"), *SOURCES)
    manifest = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "sha256": {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs},
    }
    (arguments.out / "inputs.json").write_text(json.dumps(manifest, indent=2) + "\n")
    records = simulate_blocks(config, original)
    with (arguments.out / "blocks.jsonl.gz").open("wb") as stream:
        with gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as compressed:
            for record in records:
                compressed.write((json.dumps(record, separators=(",", ":")) + "\n").encode())
    report = summarize_blocks(records, config)
    (arguments.out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
