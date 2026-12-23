# Next Codex request

Read AGENTS.md, README.md, ISOLATION_GATE.md, and isolation_matrix.pending.json.
The mechanical baseline is bba436aaa46dbcbb6ab21764f703eb6bd69fd2df.

Design and implement the isolated-worker infrastructure first. Inspect installed
capabilities. Bind actual identities, permissions, mounts, network rules, transport,
executor and observer configuration to a full Git SHA and retained environment manifest.
Use synthetic fixtures only. Keep observer evidence and credentials inaccessible to nodes,
and independently witness that custody. Never infer denied reads from unchanged hashes.

Qualify the observer with separately authorized positive controls for successful reads,
writes, connections and effects. Execute the registered probes and record PASS, FAIL,
or UNRESOLVED for each tested boundary. Missing observation is UNRESOLVED, not denial.
Do not introduce the model adapter until the required isolation matrix passes.
After introducing it, repeat verification against the resulting revision/configuration.
Adapter containment and local LLM behavioral compliance are separate findings.

Keep work project-scoped. Preserve inherited research. Report administrator install
or restart requirements before attempting them. Do not change global security settings.
Run python -m unittest discover -s tests -v and python run_pilot.py after behavior changes.
Return exact changes, evidence, tested boundaries and remaining gaps.
