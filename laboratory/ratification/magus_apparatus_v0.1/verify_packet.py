#!/usr/bin/env python3
"""Verify packet snapshots and recorded input digests; never execute source snapshots."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PREFIX = HERE.relative_to(REPO).as_posix()
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--git-ref", help="INDEX or an exact committed revision; omitted reads worktree")
args = parser.parse_args()

def read(path):
    if args.git_ref:
        ref = ":" if args.git_ref == "INDEX" else args.git_ref + ":"
        return subprocess.check_output(["git","-C",str(REPO),"show",ref+PREFIX+"/"+path])
    return (HERE/path).read_bytes()
def obj(path): return json.loads(read(path))
def sha(raw): return hashlib.sha256(raw).hexdigest()

source_dir = "evidence/source_audit_001/"
vault_dir = "evidence/obsidian_audit_001/"
manifest = obj(source_dir+"source_manifest.json")
source_receipt = obj(source_dir+"receipt.json")
vault_receipt = obj(vault_dir+"receipt.json")
bindings = obj("source_bindings.json")
checks = []
for item in manifest["sources"]:
    checks.append((item["id"],sha(read(source_dir+item["snapshot"]))==item["sha256"]))
for item in vault_receipt["files"]:
    checks.append((item["path"],sha(read(vault_dir+"sources/"+item["path"]))==item["sha256"]))
for path, expected in [
    ("audit_sources.py",source_receipt["auditor_sha256"]),
    ("audit_obsidian.py",vault_receipt["auditor_sha256"]),
    ("source_bindings.json",source_receipt["source_bindings_sha256"]),
    ("ratification_contract.json",source_receipt["ratification_contract_sha256"]),
]:
    checks.append((path,sha(read(path))==expected))
checks.append(("source_coordinates",[(s["id"],s["commit"],s["path"]) for s in manifest["sources"]]
              ==[(s["id"],s["commit"],s["path"]) for s in bindings["sources"]]))
failed = [name for name, passed in checks if not passed]
print(json.dumps({"verification":"PASS" if not failed else "FAIL","checks":len(checks),
                  "failed":failed,"byte_source":args.git_ref or "WORKTREE"},indent=2))
raise SystemExit(1 if failed else 0)
