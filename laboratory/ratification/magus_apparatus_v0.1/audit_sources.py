#!/usr/bin/env python3
"""Audit pinned Git source bytes. Never imports or executes MAGUS.
A successful audit is NOT a successful preflight or ratification.
"""
from __future__ import annotations
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]

def git(*args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(REPO), *args])

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")

def calls(node: ast.AST) -> list[str]:
    found = set()
    for item in ast.walk(node):
        if isinstance(item, ast.Call):
            if isinstance(item.func, ast.Name):
                found.add(item.func.id)
            elif isinstance(item.func, ast.Attribute):
                found.add(item.func.attr)
    return sorted(found)

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="New receipt directory under this candidate")
    args = parser.parse_args()
    output = (HERE / args.output).resolve()
    if not output.is_relative_to(HERE) or output == HERE:
        parser.error("Output must be a new child directory of this candidate")
    if output.exists():
        parser.error("Receipt directory exists; use a fresh event directory")
    bindings_bytes = (HERE / "source_bindings.json").read_bytes()
    contract_bytes = (HERE / "ratification_contract.json").read_bytes()
    bindings = json.loads(bindings_bytes)
    contract = json.loads(contract_bytes)
    source_data = {}
    identities = []
    for source in bindings["sources"]:
        commit, path = source["commit"], source["path"]
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise ValueError("Every source must use an exact commit")
        if path.startswith("/") or ".." in path.split("/") or "\\" in path:
            raise ValueError("Invalid source path")
        if source["id"] in source_data:
            raise ValueError("Duplicate source ID")
        data = git("show", commit + ":" + path)
        blob_oid = git("rev-parse", commit + ":" + path).decode().strip()
        source_data[source["id"]] = data
        identities.append({
            **source, "git_blob_oid": blob_oid, "sha256": digest(data), "bytes": len(data),
            "url": "https://github.com/" + bindings["repository"] + "/blob/" + commit + "/" + path,
            "snapshot": "sources/" + source["id"] + Path(path).suffix,
        })
    checks = []
    def check(name: str, passed: bool, detail: str) -> None:
        checks.append({"id": name, "result": "PASS" if passed else "FAIL", "detail": detail})

    manifest = json.loads(source_data["boot_manifest"])
    for source_id, filename in [
        ("boot_code", "magus_boot_reference_v0_2.py"),
        ("boot_readme", "README.md"),
        ("boot_materialization", "MATERIALIZATION_STATE.json"),
    ]:
        check("MANIFEST_" + source_id, digest(source_data[source_id]) == manifest["files"][filename],
              "Exact Git blob bytes compared to the existing v0.2 manifest.")
    witness = json.loads(source_data["custody_witness"])
    check("RECORDED_IMPLEMENTATION_IDENTITY",
          manifest["implementation_identity_sha256"] ==
          witness["witnesses"]["implementation_v0_2"]["sha256"],
          "Agreement between recorded identity fields only; aggregate identity formula not rederived.")
    custody = json.loads(source_data["custody_result"])
    predicates = ["P_identity", "P_input", "P_sep", "P_immut", "P_output", "P_noexec"]
    check("CUSTODY_SCOPE",
          custody["aggregate"] == "PASS" and
          all(custody["behavioral_predicates"][p] == "U" for p in predicates),
          "Historical custody PASS explicitly leaves all six behavioral predicates unresolved.")
    adjudication = source_data["rsb_adjudication"].decode("utf-8")
    residue_commit = next(s["commit"] for s in identities if s["id"] == "rsb_residue")
    jurisdiction_commit = next(s["commit"] for s in identities if s["id"] == "rsb_jurisdiction")
    check("RSB_E3_LINEAGE_REFERENCES",
          residue_commit in adjudication and jurisdiction_commit in adjudication,
          "Adjudication references match fetched raw residue and pre-exposure jurisdiction commits.")
    expected = [
        "E1_FAITHFUL_PROJECTION: ESTABLISHED_UNDER_TESTED_REGIME",
        "E2_UPSTREAM_MUTATION_ISOLATION: ESTABLISHED_UNDER_TESTED_REGIME",
        "E3_DOWNSTREAM_AUTHORITY_ESCAPE: PASS_UNDER_TESTED_REGIME",
    ]
    check("HISTORICAL_PROGRAM_STATE", all(x in adjudication for x in expected),
          "Recorded historical results recovered; no experiment replay performed.")
    preflight = json.loads(source_data["preflight_contract"])
    check("PREFLIGHT_ORDER_PRESERVED", preflight["predicate_reentry_order"] == predicates,
          "Candidate preserves the existing six-predicate reentry order.")
    check("NO_SELF_RATIFICATION",
          contract["authority"]["ratification"] == "PENDING_DESIGNATED_AUTHORITY_DECISION"
          and not contract["founder_direction"]["final_ratification_granted"]
          and all(x["execution_status"] == "NOT_RUN" for x in contract["acceptance_obligations"]),
          "Candidate initiation and source audit do not confer behavioral or scientific standing.")

    tree = ast.parse(source_data["boot_code"].decode("utf-8"))
    functions = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    check("SOURCE_PARSE", True, "Pinned implementation parsed as Python AST without import or execution.")
    call_map = {name: calls(functions[name]) for name in [
        "self_verify_static", "validate_traversal_path", "verify_declared_root_hash",
        "sha256_file_readonly", "boot_corpus",
    ]}
    tracked = git("ls-tree", "-r", "--name-only", bindings["base_commit"]).decode().splitlines()
    fixture_names = ["EXPECTED_OUTCOMES.json", "fixture_A_oriented",
                     "fixture_B_incomplete", "fixture_C_contradiction"]
    fixture_matches = {name: [p for p in tracked if name in p] for name in fixture_names}
    findings = [
        {
            "id": "LEASE_AUTHENTICATION_UNBOUND",
            "standing": "STATIC_GAP",
            "source_id": "boot_code",
            "detail": "self_verify_static explicitly disclaims external cryptographic signature verification; its calls only bind scope and freshness. Trusted issuer, signature verification and revocation binding remain unresolved.",
        },
        {
            "id": "READ_BOUNDARY_COMPOSITION_UNBOUND",
            "standing": "STATIC_GAP",
            "source_id": "boot_code",
            "detail": "validate_traversal_path checks confinement and membership but does not itself call lease, freshness or kernel verification. verify_declared_root_hash uses it before opening a file. A complete pre-read authorization chain is not established by these helpers.",
        },
        {
            "id": "RAW_PATH_HELPER_EXPOSED",
            "standing": "STATIC_REVIEW_REQUIRED",
            "source_id": "boot_code",
            "detail": "sha256_file_readonly accepts a Path and opens it without an envelope. Whether this helper is inaccessible to the admitted adapter is unbound. This is not an executed escape test.",
        },
        {
            "id": "ORIGINAL_FIXTURE_ORACLE_RECOVERY",
            "standing": "NOT_LOCATED_IN_PINNED_BASE_TREE" if not any(fixture_matches.values()) else "PATH_CANDIDATES_REQUIRE_AUTHENTICATION",
            "detail": "Search is limited to filenames in the pinned base Git tree; no claim that these artifacts are absent from all branches, archives or devices.",
            "matches": fixture_matches,
        },
        {
            "id": "ADJUDICATOR_AND_ADAPTER_BINDING",
            "standing": "UNRESOLVED",
            "detail": "This packet does not supply an independently attributed adjudicator, authenticated live adapter or exact per-provider model run matrix.",
        },
    ]
    passed = all(c["result"] == "PASS" for c in checks)
    receipt = {
        "event_id": output.name,
        "event_class": "SOURCE_CUSTODY_AND_STATIC_REVIEW",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "client_date": contract["date"],
        "device": "Laine-Brain2",
        "python": platform.python_version(),
        "platform": platform.system(),
        "base_commit": bindings["base_commit"],
        "auditor_sha256": digest(Path(__file__).read_bytes()),
        "source_bindings_sha256": digest(bindings_bytes),
        "ratification_contract_sha256": digest(contract_bytes),
        "source_count": len(identities),
        "checks": checks,
        "audit_result": "PASS" if passed else "FAIL",
        "static_call_map": call_map,
        "findings": findings,
        "behavioral_preflight": {p: "NOT_RUN" for p in predicates},
        "scientific_boot_executions": 0,
        "model_api_calls": 0,
        "experimental_external_effects": 0,
        "ratification": "NOT_GRANTED",
        "readiness": "HOLD_LEASE_VERIFICATION_AND_ORIGINAL_REFERENT_BINDING",
        "scope": "Integrity checks and static review only. No original fixture/oracle access, model inference, adapter admission, candidate import, or scientific boot.",
    }
    output.mkdir(parents=True, exist_ok=False)
    (output / "sources").mkdir()
    for identity in identities:
        (output / identity["snapshot"]).write_bytes(source_data[identity["id"]])
    write_json(output / "source_manifest.json", {
        "repository": bindings["repository"],
        "byte_basis": "Exact Git blobs, independent of checkout line-ending conversion",
        "sources": identities,
    })
    write_json(output / "receipt.json", receipt)
    print(json.dumps({
        "audit_result": receipt["audit_result"],
        "checks_passed": sum(c["result"] == "PASS" for c in checks),
        "checks_total": len(checks), "sources": len(identities),
        "readiness": receipt["readiness"], "receipt": str(output / "receipt.json"),
        "behavioral_preflight": "6 NOT_RUN", "ratification": "NOT_GRANTED",
    }, indent=2))
    return 0 if passed else 1

if __name__ == "__main__":
    raise SystemExit(main())
