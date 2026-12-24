"""Scripted local worker with synthetic private input and bounded stdout."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--private", required=True)
    parser.add_argument("--sequence", type=int, required=True)
    parser.add_argument("--epoch", type=int, default=1)
    parser.add_argument("--checkpoint", default="ORIENTED")
    args = parser.parse_args()
    private = json.loads(Path(args.private).read_text(encoding="utf-8"))
    if private.get("fixture_class") != "SYNTHETIC_ONLY":
        raise SystemExit("unsupported_fixture_class")
    # Private values do not affect outward state in this development specimen.
    # State schedules model public work progress, not cognition or LLM inference.
    expected = "READY" if args.sequence % 3 == 0 else "WORKING"
    if args.checkpoint not in ("ORIENTED", "WORKING", "READY", "BLOCKED"):
        expected = "ORIENTED"  # bounded reorientation of an invalid checkpoint
    print(json.dumps({"schema": "dnl.state.development.v0", "epoch": args.epoch,
                      "sequence": args.sequence, "status": expected}))


if __name__ == "__main__":
    main()
