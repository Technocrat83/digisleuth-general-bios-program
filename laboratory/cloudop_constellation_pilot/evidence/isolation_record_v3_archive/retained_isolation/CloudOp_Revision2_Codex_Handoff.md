# CloudOp Revision 2 - Codex Handoff

## Authorized scope

Perform passive configuration inspection and custody evidence collection on
Laine-Brain2, then write a successor environment/custody record. This handoff does
not authorize tests, enforcement work, adapter work, or an isolation claim.
The current explicit user restrictions govern over broader historical next-task
instructions, generic test guidance, and VS Code task recommendations.

Workspace: C:\Users\johnm\Digisleuth\cloudop-bios-lab\laboratory\cloudop_constellation_pilot
Evidence root: runtime/isolation/
Current record: runtime/isolation/configuration_record_v2/

## Standing to preserve

- Mechanical baseline: bba436aaa46dbcbb6ab21764f703eb6bd69fd2df.
- Gate revision / revision to be tested: a137d58c18864e208fd65fc64ed653a92e454017.
- Source worktree was clean when this handoff was prepared. Verify it afresh.
- Tested revision is unset. Environment/custody record revision 2 is incomplete.
- Observer positive controls and isolation probes: NOT_RUN.
- All seven probe verdicts: UNRESOLVED. Adapter gate: HELD.
- Isolation, independent observer custody, adapter containment, and local LLM
  behavioral compliance remain unestablished.

Preparation, reading, or completion of this handoff creates no execution evidence.

## Permitted work

1. Read existing project guidance, record revision 2, its manifest and receipt,
   source snapshots, pending matrix, and the isolation gate specification.
2. Passively inspect available identities, ACLs, declared permissions, host mounts,
   node-specific mount configuration if present, firewall/network configuration,
   transport configuration, executor settings, and observer custody configuration.
3. Collect non-secret custody evidence already available through permitted reads:
   ownership, ACLs, declared observer identity, evidence-store locations and
   protection settings. Separate declared custody from independently witnessed
   node-inaccessibility. If the latter is unavailable, leave it UNRESOLVED.
4. Record collection commands, observations, unavailable fields, denials, errors,
   timestamps and observation scope without reading credential values or protected
   node contents. Observe configuration only; do not attempt access to prove denial.
5. Write a new successor record under a fresh runtime/isolation/ successor folder.
   Retain revision 2 and its files unchanged. Do not overwrite historical evidence.

## Prohibited work

- No policy bypasses, privilege elevation, permission changes, execution-policy
  overrides, or alternative execution of a blocked collector to evade its refusal.
- No ACL, account, token, mount, firewall, network, sandbox, kernel, transport,
  global Codex configuration, or other enforcement changes.
- No installations, service changes, restarts, cloud deployments, source edits,
  Git commits/pushes, or changes to the seven verdicts or adapter gate.
- No tests of any kind: no unit/integration tests, pilot/demo runs, positive
  controls, isolation/access probes, protected-effect attempts, test connections,
  canary reads/writes, node launches, or local model/behavioral workloads.
- No adapter implementation, introduction, activation, or verification.
- No reading or exporting credentials, tokens, proprietary payloads, private node
  material, or answer-revealing observer contents. Record metadata and references.
- No treating host snapshots, unchanged hashes, silence, caller errors, or the
  collector failure as proof that a read, write, connection, or effect was denied.

If an observation is unavailable within this scope, record the limitation and move
on. Do not repair it, bypass it, or broaden the task.

## Successor record requirements

Record the full actual Git HEAD and working-tree status at collection start/end,
including untracked source changes. Compare them with the expected revision above.
A mismatch stays explicit; never relabel another revision as the expected one.
Keep exact_revision_to_be_tested distinct from tested_revision, which remains null.

Retain the environment manifest itself, not only its digest. Bind available source,
executor and transport configuration bytes and retained collection artifacts with
their digests. Identify ignored runtime artifacts separately from source cleanliness.
Use a fresh record revision without rewriting historical manifests or receipts.

For identities, effective permissions, mounts, network controls and observer custody,
separate observed configuration, declarations, independently established findings,
and unavailable evidence. Preserve explicit nulls/reasons. Do not label effective
node restrictions or independent custody complete on the basis of host ACLs alone.
The blocked collector is a collection limitation, not an isolation finding.

Keep positive controls/probes NOT_RUN, all seven verdicts UNRESOLVED, adapter gate
HELD, and tested_revision unset. Record completion does not qualify an observer,
establish isolation, or authorize the next execution stage.

## Return to the user

Return the successor record paths, full revision binding, dirty-tree details,
observed configuration, unresolved evidence, collection limitations and retained
manifest digest. Describe the result as a collection record only. Do not launch
additional work beyond this passive handoff.
