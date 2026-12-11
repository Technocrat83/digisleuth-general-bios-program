"""Run bounded product checks and retain revision-bound raw build evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

import yaml


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    product = "products/expertise_compiler"
    output = args.out_dir.resolve()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    tracked = subprocess.check_output(["git", "ls-files", "-z", "--", product, ".vscode", "Digisleuth.code-workspace", ".gitignore", ".gitattributes"], cwd=root).decode().split("\0")
    tracked = [name for name in tracked if name and "/evidence/" not in name]
    if not tracked or subprocess.check_output(["git", "status", "--porcelain", "--", product, ".vscode", "Digisleuth.code-workspace", ".gitignore", ".gitattributes"], cwd=root).strip():
        parser.error("commit the product source before recording a revision-bound build")
    hashes = {name: digest(root / name) for name in tracked}
    output.mkdir(parents=True, exist_ok=False)
    commands = [
        [sys.executable, "-m", "unittest", "discover", "-s", product + "/tests", "-v"],
        [sys.executable, product + "/compiler.py", "compile", "--source", product + "/examples/operator_notes.txt", "--intake", product + "/examples/intake.json", "--out-dir", str(output / "bundle")],
        [sys.executable, product + "/compiler.py", "validate", "--bundle", str(output / "bundle")],
    ]
    records = []
    failed = False
    for index, command in enumerate(commands, 1):
        if failed:
            records.append({"command": command, "status": "NOT_RUN", "exit_code": None})
            continue
        result = subprocess.run(command, cwd=root, capture_output=True, encoding="utf-8", errors="replace")
        stdout, stderr = output / f"step-{index}.stdout.txt", output / f"step-{index}.stderr.txt"
        stdout.write_text(result.stdout, encoding="utf-8", newline="\n")
        stderr.write_text(result.stderr, encoding="utf-8", newline="\n")
        records.append({"command": command, "status": "PASS" if result.returncode == 0 else "FAIL", "exit_code": result.returncode,
                        "stdout": stdout.name, "stdout_sha256": digest(stdout), "stderr": stderr.name, "stderr_sha256": digest(stderr)})
        failed = result.returncode != 0
    after_hashes = {name: digest(root / name) for name in tracked}
    source_unchanged = hashes == after_hashes
    after_revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    revision_unchanged = revision == after_revision
    passed = not failed and source_unchanged and revision_unchanged
    receipt = {"schema": "DIGISLEUTH_PRODUCT_BUILD_WITNESS_v0.1", "product": "business_expertise_compiler", "product_version": "0.1.0",
               "recorded_at_utc": datetime.now(timezone.utc).isoformat(), "repository_revision": revision,
               "source_hashes": hashes, "source_unchanged_during_checks": source_unchanged, "revision_unchanged_during_checks": revision_unchanged,
               "environment": {"python": platform.python_version(), "pyyaml": yaml.__version__, "platform": platform.platform()},
               "steps": records, "status": "PASS_WITHIN_RECORDED_SCOPE" if passed else "FAIL_OR_SOURCE_CHANGED",
               "witness_class": "LOCAL_BUILD_OBSERVATION", "independent_reproduction": "NOT_PERFORMED",
               "runtime_ingestion": "NOT_INTEGRATED", "canon_effect": "NONE", "authority_effect": "NONE"}
    (output / "build-witness.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{receipt['status']}: {output / 'build-witness.json'}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
