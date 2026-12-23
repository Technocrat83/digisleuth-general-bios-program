# CloudOp BIOS Organism Pilot

The Enterpriser's Clearing House CloudOp operation / Digisleuth BIOS Theorem.

This is the first runnable infrastructure specimen for Holographic Node Constellations:
two scripted local workers, an external kernel coordinator, a restricted queue, and
an authorized constellation projection. All private inputs are synthetic.

## Run in VS Code

Open `CloudOp-BIOS.code-workspace`. In **Terminal > Run Task**, choose:

- **BIOS: verify boundaries** — unit and subprocess integration tests.
- **BIOS: run synthetic constellation** — finite run and `runtime/latest.json`.

No package installation is needed; Python 3.12 and its standard library suffice.
The workspace focuses the Codex sidebar on this pilot. Codex is the development
assistant; it is not the sovereign-node model runtime. Use `CODEX_NEXT_TASK.md`
as the scoped starting request for later engineering.

## What runs

`run_pilot.py` owns the trusted host coordinator (`kernel.py`). It launches each
`node_worker.py` process with that node's own synthetic input path, obtains a typed
state packet, validates release fields, and admits it to a restricted route.
Worker identity is assigned from the host's worker handle. Packets cannot declare
their own identity. Delivery rechecks the current route and source epoch.

The development vocabulary permits ORIENTED, WORKING, READY, and BLOCKED, plus
fixed schema/epoch/sequence fields. Unknown fields and free-text statuses are denied.
The queue owns a copy of admitted state. Replay and out-of-order submission are denied.
Queued messages lose delivery entitlement when a route is revoked or its source
epoch is superseded. Projected snapshots label route validity and epoch freshness.

The demo exchanges state in both directions, corrects an invalid scripted checkpoint,
then revokes a route with a message pending. It drains the queue and joins each
worker process. The default is 12 steps per node; `--steps` allows 1–500.

## Evidence and limits

This is executable **synthetic mechanical infrastructure**, not an LLM experiment.
DNL and GLYPH here are explicitly development adapters, not certified implementations
of the canonical protocols. Canonical grammar, semantic contract, compiler, and
interpreter bindings remain open.

Windows workers currently run under the same OS user. Separate processes and paths
do not establish a security boundary: a modified worker could access peer files,
host files, or the network. The worker lacks no ambient OS privileges merely because
the API hides them. Kernel policy remains mutable by code with that user's access.
Do not place real proprietary data or credentials in this pilot.

Identical paired transcripts establish only that these scripted workers do not vary
their registered output when synthetic private values change. The finite status
vocabulary alone cannot prevent deliberate covert encoding. Timing, packet size,
network traffic, colluding models, and unrestricted cumulative disclosure are not
measured here. No universal confidentiality, protocol conformance, or sovereignty
claim follows from passing tests. The renderer uses admitted state only.

The next infrastructure milestone is enforceable isolation with controlled input,
output, filesystem, and network boundaries, followed by a bound local model adapter.
Long-horizon BIOS organism behavior and the General BIOS Theorem remain untested.

## Lineage

Prepared on Laine-Brain2 on 2026-12-23 in a separate Git worktree based on
`fdfd4845fab8088d388da271fc92716695a742df`. Existing PGE and Obsidian work is preserved.
No global Codex settings, credentials, cloud deployments, or existing freezes change.

## Isolation evidence gate

Read ISOLATION_GATE.md and isolation_matrix.pending.json before assigning any
isolation PASS. Read outcomes and node-visible disclosure are separate from
modification evidence. Observer qualification and independent custody evidence are
required. All seven isolation probes and all four positive controls remain NOT_RUN.
Bind full revisions and retained environment manifests; unknown fields remain open.
The model adapter stays gated on isolation, with re-verification after introduction.
