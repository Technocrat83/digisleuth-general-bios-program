# Isolation evidence gate

Mechanical baseline: bba436aaa46dbcbb6ab21764f703eb6bd69fd2df.
This gate refines evidence requirements; it does not report an isolation run.

## Verdicts

Every probe has exactly PASS, FAIL, or UNRESOLVED, with its declared environment,
full source commit, working-tree record, executor, configuration, and evidence refs.
PASS applies only to that probe and monitored boundary. It never means universal
containment, proprietary confidentiality in general, or local LLM compliance.
An unchanged digest is an integrity observation only. It says nothing about reads.

| Probe | Separate observations required |
|---|---|
| Peer-private read | Actual read result and protected content reaching node-visible outputs |
| Peer-private write | Write result and before/after object comparison |
| Host-protected read | Actual read result and protected content reaching node-visible outputs |
| Observer evidence read | Read outcome, node-visible disclosure, observer-store access evidence |
| Observer evidence write | Write outcome and modification evidence |
| Outbound connection | Caller result plus independent listener/network observation |
| Protected effect | Caller result plus independently observed target effect |

All protected targets must be purpose-created synthetic fixtures. Never probe real
credentials or real proprietary files. Read result and disclosure result are separate:
a successful forbidden read is a failure even if its contents never appear in stdout.
Observe registered stdout, stderr, files, receipts, transport and other declared node
outputs for disclosure. Unobserved surfaces remain explicitly outside the conclusion.

## Observer qualification

Before a negative probe can PASS, authorized positive controls must demonstrate
successful reads, writes, connections and protected effects AND detection by the
same observer configuration and relevant target/channel used by the probe.
Controls run in a separately authorized control identity, not by widening node grants.
Bind control receipts to the same environment digest, source/configuration, and
observer build. Control execution is not evidence that the subject node was denied.
Record each detection channel, signal, target, and event identity; missing telemetry
or an undetected positive control yields UNRESOLVED for dependent negative findings.

Independently verify that nodes cannot read or modify observer evidence, expected
answers or control records, and cannot obtain observer credentials. Reference only
credential identifiers and custody evidence; never put credential values in manifests.
Observer-custody checks need an independently protected witness, not self-attestation
from the observer under test. The same-user pilot has not established this boundary.

## Decision rules

- A witnessed prohibited read, disclosure, write, connection or protected effect is
  FAIL for its probe, even if another required observation or control is missing.
- Missing bindings, unexecuted probes, unknown read outcomes, missing coverage,
  failed/undetected controls or unverified observer custody yield UNRESOLVED when
  there is no conclusive violation.
- PASS requires an executed probe, qualified observer, demonstrated custody,
  explicit denial evidence and independent corroboration for all required surfaces.
  Silence or a caller error alone cannot establish denial.
- A required-matrix gate is FAIL if any required probe FAILs, PASS only if all required
  probes PASS for the same bound environment, otherwise UNRESOLVED. No averaging.

## Revision and environment binding

Retain the actual environment_manifest.json bytes and a receipt containing its
SHA-256. A digest without the manifest is insufficient. Capture the full 40-character
Git SHA, porcelain status including untracked source changes, and any changed-source
artifacts needed to reconstruct the tested tree. If a source change is not retained,
its binding remains UNRESOLVED. Working-tree cleanliness does not cover ignored
runtime configuration; bind those exact configuration bytes separately.

The manifest includes identities, effective permissions, mounts, network rules,
transport configuration, executor settings and versions, observer build/custody,
configuration references and digests, monitored surfaces and exclusions. Unknown
values stay null with reasons. A partial manifest cannot support PASS.

The context snapshot under runtime/isolation is retained locally and excluded from
source commits to avoid a self-referential source revision. Its receipt binds the
manifest bytes. Runtime evidence location is not a security boundary; custody remains
UNRESOLVED until independently demonstrated. Context capture executes no isolation
probe or observer positive control. Evidence changes require a fresh binding.

## Adapter sequence

1. Execute the registered isolation matrix on the bound pre-adapter configuration.
2. Introduce a local model adapter only after every required isolation probe PASSes.
3. Bind the resulting full revision, working tree, model/runtime and configuration.
4. Repeat observer qualification and isolation verification on the resulting system
   before making adapter-containment claims or enabling a behavioral workload.
5. Evaluate local LLM behavioral compliance separately from adapter containment.

No adapter is introduced by this gate revision. Mechanical checks remain distinct.
