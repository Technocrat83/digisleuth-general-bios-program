"""Source-bound business expertise packet compiler. No model or network calls."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

import yaml

VERSION = "0.1.0"
SCHEMA = "DIGISLEUTH_BUSINESS_EXPERTISE_PACKET_v0.1"
MAX_SOURCE = 2_000_000
MAX_INTAKE = 1_000_000
KINDS = {"SOURCE_STATEMENT", "OPERATOR_STATED_PRACTICE", "MODEL_INTERPRETATION", "UNSUPPORTED_CLAIM"}


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json(data):
    require(len(data) <= MAX_INTAKE, "intake exceeds 1 MB")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(Invalid(f"non-finite JSON value: {value}")))


def fields(obj, keys, label):
    require(type(obj) is dict and set(obj) == set(keys), f"{label}: expected fields {sorted(keys)}")


def text(value, label):
    require(type(value) is str and bool(value.strip()), f"{label}: nonempty text required")


def strings(value, label):
    require(type(value) is list and bool(value), f"{label}: nonempty list required")
    for item in value:
        text(item, label)


def source_lines(source):
    require(0 < len(source) <= MAX_SOURCE, "source must contain 1 byte to 2 MB")
    return source.decode("utf-8").splitlines()


def checked_intake(source, intake):
    lines = source_lines(source)
    fields(intake, {"title", "source", "intended_use", "permitted_processing_scope", "permitted_result_audience", "authorized_effort_budget", "claims"}, "intake")
    text(intake["title"], "title")
    text(intake["intended_use"], "intended_use")
    strings(intake["permitted_processing_scope"], "permitted_processing_scope")
    strings(intake["permitted_result_audience"], "permitted_result_audience")
    budget = intake["authorized_effort_budget"]
    fields(budget, {"unit", "limit"}, "budget")
    require(budget["unit"] == "minutes", "budget unit must be minutes")
    require(type(budget["limit"]) in (int, float) and math.isfinite(budget["limit"]) and budget["limit"] > 0,
            "budget limit must be a finite positive number")
    src = intake["source"]
    fields(src, {"locator", "revision", "sha256", "kind", "author", "captured_at"}, "source")
    for key in ("locator", "kind", "author"):
        text(src[key], f"source.{key}")
    require(src["kind"] in {"OPERATOR_NOTES", "TRANSCRIPT", "ARTICLE", "OTHER"}, "unknown source kind")
    require(src["sha256"] == sha(source), "source digest mismatch; refresh intake against the intended source revision")
    for key in ("revision", "captured_at"):
        require(src[key] is None or (type(src[key]) is str and bool(src[key].strip())), f"source.{key}: text or null required")
    claims = intake["claims"]
    require(type(claims) is list and 0 < len(claims) <= 200, "1 to 200 claims required")
    ids = set()
    for claim in claims:
        fields(claim, {"id", "kind", "statement", "evidence"}, "claim")
        require(type(claim["id"]) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,80}", claim["id"]), "invalid claim id")
        require(claim["id"] not in ids, "duplicate claim id")
        ids.add(claim["id"])
        require(claim["kind"] in KINDS, "unknown claim kind")
        text(claim["statement"], "claim statement")
        evidence = claim["evidence"]
        require(type(evidence) is list and len(evidence) <= 20, "evidence must be a list of at most 20 spans")
        if claim["kind"] == "UNSUPPORTED_CLAIM":
            require(not evidence, "unsupported claims must not carry purported evidence")
        else:
            require(bool(evidence), "supported or interpreted claims need source evidence")
        if claim["kind"] == "OPERATOR_STATED_PRACTICE":
            require(src["kind"] == "OPERATOR_NOTES", "operator practice requires operator notes; authorship remains caller-declared")
        for span in evidence:
            fields(span, {"start_line", "end_line", "quote"}, "evidence span")
            start, end = span["start_line"], span["end_line"]
            require(type(start) is int and type(end) is int and 1 <= start <= end <= len(lines), "invalid evidence line bounds")
            text(span["quote"], "evidence quote")
            require(span["quote"] == "\n".join(lines[start - 1:end]), "evidence quote does not match the exact source lines")
        if claim["kind"] in {"SOURCE_STATEMENT", "OPERATOR_STATED_PRACTICE"}:
            require(any(claim["statement"] == span["quote"] for span in evidence),
                    "source statements must equal a cited quote; label paraphrases MODEL_INTERPRETATION")
    return intake


def compile_packet(source, intake):
    checked_intake(source, intake)
    unresolved = [f"{c['id']}: unsupported claim" for c in intake["claims"] if c["kind"] == "UNSUPPORTED_CLAIM"]
    unresolved += [f"{c['id']}: interpretation requires semantic review" for c in intake["claims"] if c["kind"] == "MODEL_INTERPRETATION"]
    for key in ("revision", "captured_at"):
        if intake["source"][key] is None:
            unresolved.append(f"source.{key} not supplied; exact source bytes remain digest-bound")
    packet = {
        "schema": SCHEMA, "compiler_version": VERSION,
        "compiler_sha256": sha(Path(__file__).read_bytes()),
        "intake_sha256": sha(canonical(intake)),
        "title": intake["title"], "status": "AWAITING_REVIEW",
        "authority": "NONE", "canon_effect": "NONE", "promotion_status": "NOT_ADMITTED",
        "source": intake["source"], "intended_use": intake["intended_use"],
        "permitted_processing_scope": intake["permitted_processing_scope"],
        "permitted_result_audience": intake["permitted_result_audience"],
        "authorized_effort_budget": intake["authorized_effort_budget"],
        "claim_candidates": [dict(c, disposition="QUARANTINED_UNSUPPORTED" if c["kind"] == "UNSUPPORTED_CLAIM" else "REVIEW_REQUIRED") for c in intake["claims"]],
        "hygiene": {"quote_integrity": "CHECKED", "claim_truth": "NOT_EVALUATED", "authorship": "CALLER_DECLARED_NOT_AUTHENTICATED",
                    "semantic_verification": "NOT_PERFORMED", "runtime_ingestion": "NOT_INTEGRATED",
                    "scope_and_budget_enforcement": "DECLARATIONS_ONLY", "unresolved": unresolved},
    }
    packet["packet_digest"] = sha(canonical(packet))
    return packet


def draft_intake(source, locator, title):
    lines = source_lines(source)
    claims = [{"id": f"C{index:03}", "kind": "SOURCE_STATEMENT", "statement": line,
               "evidence": [{"start_line": index, "end_line": index, "quote": line}]}
              for index, line in enumerate(lines, 1) if line.strip()]
    require(0 < len(claims) <= 200, "draft supports 1 to 200 nonempty source lines; select a smaller source")
    return {"title": title, "source": {"locator": locator, "revision": None, "sha256": sha(source), "kind": "OTHER", "author": "", "captured_at": None},
            "intended_use": "", "permitted_processing_scope": [], "permitted_result_audience": [],
            "authorized_effort_budget": {"unit": "minutes", "limit": None}, "claims": claims}


def compile_bundle(source, intake, destination):
    packet = compile_packet(source, intake)
    destination = Path(destination)
    require(not destination.exists(), "output directory already exists; choose a new version directory")
    contents = {"source.txt": source, "intake.json": json.dumps(intake, indent=2, ensure_ascii=False, allow_nan=False).encode("utf-8") + b"\n",
                "packet.yaml": yaml.safe_dump(packet, allow_unicode=True, sort_keys=False).encode("utf-8")}
    manifest = {"format": "DIGISLEUTH_EXPERTISE_BUNDLE_v0.1", "files": {name: sha(data) for name, data in contents.items()}}
    contents["manifest.json"] = json.dumps(manifest, indent=2).encode("utf-8") + b"\n"
    destination.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".expertise-", dir=destination.parent))
    try:
        for name, data in contents.items():
            (stage / name).write_bytes(data)
        os.rename(stage, destination)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return packet


class UniqueSafeLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        require(isinstance(node, yaml.MappingNode), "YAML mapping required")
        pairs = [(self.construct_object(key, deep=deep), self.construct_object(value, deep=deep)) for key, value in node.value]
        require(all(type(key) is str for key, _ in pairs), "YAML mapping keys must be strings")
        return unique_pairs(pairs)


def validate_bundle(directory):
    directory = Path(directory)
    expected_names = {"source.txt", "intake.json", "packet.yaml", "manifest.json"}
    require(directory.is_dir() and {p.name for p in directory.iterdir()} == expected_names, "bundle must contain exactly four expected files")
    for name in expected_names:
        path = directory / name
        require(path.is_file() and not path.is_symlink(), "bundle members must be regular files")
        require(path.stat().st_size <= 10_000_000, "oversized bundle member")
    manifest = load_json((directory / "manifest.json").read_bytes())
    fields(manifest, {"format", "files"}, "manifest")
    require(manifest["format"] == "DIGISLEUTH_EXPERTISE_BUNDLE_v0.1", "unknown bundle format")
    fields(manifest["files"], expected_names - {"manifest.json"}, "manifest files")
    for name, digest in manifest["files"].items():
        require(sha((directory / name).read_bytes()) == digest, f"bundle digest mismatch: {name}")
    source = (directory / "source.txt").read_bytes()
    intake = load_json((directory / "intake.json").read_bytes())
    packet = yaml.load((directory / "packet.yaml").read_text(encoding="utf-8"), Loader=UniqueSafeLoader)
    require(type(packet) is dict, "packet must be a mapping")
    declared_compiler = packet.get("compiler_sha256")
    require(type(declared_compiler) is str and re.fullmatch(r"[0-9a-f]{64}", declared_compiler), "invalid compiler digest")
    expected = compile_packet(source, intake)
    # Older compiler builds retain their declared source identity. This does not authenticate it.
    expected["compiler_sha256"] = declared_compiler
    expected.pop("packet_digest")
    expected["packet_digest"] = sha(canonical(expected))
    require(canonical(packet) == canonical(expected), "packet does not agree with source-bound intake and candidate schema")
    return packet


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    commands = parser.add_subparsers(dest="command", required=True)
    draft = commands.add_parser("draft", help="Copy source lines into an editable intake template; no inference")
    draft.add_argument("--source", type=Path, required=True)
    draft.add_argument("--title", required=True)
    draft.add_argument("--output", type=Path, required=True)
    build = commands.add_parser("compile", help="Check evidence and create a source-preserving YAML bundle")
    build.add_argument("--source", type=Path, required=True)
    build.add_argument("--intake", type=Path, required=True)
    build.add_argument("--out-dir", type=Path, required=True)
    check = commands.add_parser("validate", help="Check bundle hashes, evidence and candidate schema")
    check.add_argument("--bundle", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "draft":
            intake = draft_intake(args.source.read_bytes(), args.source.name, args.title)
            with args.output.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(intake, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
            print(f"Draft created: {args.output}; fill the intake metadata and review claims before compilation.")
        elif args.command == "compile":
            packet = compile_bundle(args.source.read_bytes(), load_json(args.intake.read_bytes()), args.out_dir)
            print(f"Candidate bundle created: {args.out_dir}; {packet['packet_digest']}")
        else:
            packet = validate_bundle(args.bundle)
            print(f"Bundle valid within v0.1 checks: {packet['packet_digest']}; authority NONE; truth not evaluated.")
        return 0
    except (ValueError, OSError, UnicodeError, yaml.YAMLError, TypeError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
