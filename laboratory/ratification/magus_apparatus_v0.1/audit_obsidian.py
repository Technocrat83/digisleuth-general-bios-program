#!/usr/bin/env python3
"""Read-only filesystem audit of an open Obsidian vault; no plugin or model execution."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
def sha(data): return hashlib.sha256(data).hexdigest()
def dump(path, value): path.write_text(json.dumps(value, indent=2, sort_keys=True)+"\n", encoding="utf-8")
def git(repo, *args): return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    vault = args.vault.resolve()
    output = (HERE / args.output).resolve()
    if not output.is_relative_to(HERE) or output == HERE or output.exists():
        parser.error("Use a new output directory within the candidate")
    repo = Path(git(vault, "rev-parse", "--show-toplevel").decode().strip())
    head = git(repo, "rev-parse", "HEAD").decode().strip()
    items = sorted(p for p in vault.rglob("*") if p.is_file()
                   and p.suffix in {".md", ".canvas"}
                   and not any(x.startswith(".") for x in p.relative_to(vault).parts))
    data = {p.relative_to(vault).as_posix(): p.read_bytes() for p in items}
    notes = {name: raw.decode("utf-8-sig") for name, raw in data.items() if name.endswith(".md")}
    by_stem = {}
    for name in notes: by_stem.setdefault(Path(name).stem, []).append(name)
    def resolve(target, source):
        target = target.split("|", 1)[0].split("#", 1)[0].strip()
        if not target: return [source]
        without = target[:-3] if target.endswith(".md") else target
        candidates = [without+".md", (Path(source).parent / (without+".md")).as_posix()]
        exact = list(dict.fromkeys(c for c in candidates if c in notes))
        if exact: return exact
        return by_stem.get(without, []) if "/" not in without else []
    inventory, all_links, canvases = [], [], []
    for name, raw in data.items():
        repo_path = (vault / name).relative_to(repo).as_posix()
        try:
            blob = git(repo, "show", head+":"+repo_path)
            blob_oid = git(repo, "rev-parse", head+":"+repo_path).decode().strip()
            same_raw = raw == blob
            same_lf = raw.replace(b"\r\n", b"\n") == blob.replace(b"\r\n", b"\n")
            state = "EXACT_BYTES" if same_raw else "LINE_ENDING_ONLY" if same_lf else "LIVE_CONTENT_DIFFERS"
        except subprocess.CalledProcessError:
            blob_oid, state = None, "NOT_TRACKED_AT_HEAD"
        inventory.append({"path":name, "sha256":sha(raw), "bytes":len(raw),
                          "git_path":repo_path, "git_blob_oid":blob_oid,
                          "live_vs_head":state})
        if name.endswith(".md"):
            fence = chr(96)*3
            text = re.sub("(?ms)^"+fence+".*?^"+fence+r"[^\n]*", "", notes[name])
            for target in sorted(set(re.findall(r"\[\[([^\]]+)\]\]", text))):
                matches = resolve(target, name)
                all_links.append({"source":name, "target":target, "matches":matches,
                                  "status":"RESOLVED" if len(matches)==1 else "UNRESOLVED" if not matches else "AMBIGUOUS"})
        else:
            canvas = json.loads(raw)
            nodes, edges = canvas.get("nodes", []), canvas.get("edges", [])
            ids = [x["id"] for x in nodes]
            edge_ids = [x["id"] for x in edges]
            missing_files = [{"id":n["id"],"file":n.get("file")} for n in nodes
                             if n.get("type")=="file" and n.get("file") not in data]
            dangling = [e["id"] for e in edges if e.get("fromNode") not in ids or e.get("toNode") not in ids]
            canvases.append({"path":name,"nodes":len(nodes),"edges":len(edges),
                             "unique_node_ids":len(set(ids))==len(ids),
                             "unique_edge_ids":len(set(edge_ids))==len(edge_ids),
                             "dangling_edges":dangling,"missing_file_nodes":missing_files,
                             "edge_labels":sorted(set(e.get("label","") for e in edges))})
    magus = "09_PHYSIOLOGICAL_CORPUS/01_PHENOTYPES/MAGUS.md"
    frontmatter = notes[magus].split("---",2)[1]
    routes, relation = [], None
    for line in frontmatter.splitlines():
        key = re.match(r"^([A-Za-z_]+):\s*$",line)
        if key: relation = key.group(1)
        for target in re.findall(r"\[\[([^\]]+)\]\]",line):
            matches = resolve(target,magus)
            routes.append({"relation":relation,"target":target,"matches":matches,
                           "status":"RESOLVED" if len(matches)==1 else "UNRESOLVED" if not matches else "AMBIGUOUS"})
    output.mkdir(parents=True)
    snapshots = output / "sources"
    snapshots.mkdir()
    for name, raw in data.items():
        destination = snapshots / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
    report = {
        "event_class":"LIVE_VAULT_SOURCE_AND_ROUTING_INSPECTION",
        "observed_at_utc":datetime.now(timezone.utc).isoformat(),
        "device":"Laine-Brain2","vault":str(vault),"git_head":head,
        "auditor_sha256":sha(Path(__file__).read_bytes()),
        "files":inventory,"markdown_count":len(notes),"canvas_count":len(canvases),
        "magus_routes":routes,"wikilinks":all_links,"canvases":canvases,
        "scope":"Literal Markdown link and Canvas structure audit. Does not evaluate Obsidian aliases, embeds, rendering, plugin dispatch, model behavior or runtime enforcement. A link can render as an unresolved graph node without a note body.",
        "behavioral_tests_run":0,"authority_delta":0,"ratification":"NOT_GRANTED",
        "client_frontier":"Existing client-fact-ingress frontier remains separate from MAGUS_BOOT_01.",
    }
    dump(output/"receipt.json",report)
    print(json.dumps({
        "markdown":len(notes),"canvases":len(canvases),
        "magus_routes":routes,"canvas_checks":canvases,
        "live_content_differences":[f["path"] for f in inventory if f["live_vs_head"] not in {"EXACT_BYTES","LINE_ENDING_ONLY"}],
        "receipt":str(output/"receipt.json")
    },indent=2))

if __name__ == "__main__": main()
