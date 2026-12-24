---
kind: cloudop_evidence_navigation
standing: UNRESOLVED
source_revision: a137d58c18864e208fd65fc64ed653a92e454017
tested_revision: null
adapter_gate: HELD
authority_effect: NONE
---

# CloudOp â€” Git Lineage

Source repository on Laine-Brain2: C:/Users/johnm/Digisleuth/cloudop-bios-lab. Pilot subtree: laboratory/cloudop_constellation_pilot.

| Binding | Revision or location |
| --- | --- |
| Mechanical baseline | bba436aaa46dbcbb6ab21764f703eb6bd69fd2df |
| Implementation/gate source | a137d58c18864e208fd65fc64ed653a92e454017 |
| Tested revision | Unset |
| Canonical note sources | laboratory/cloudop_constellation_pilot/obsidian_routing/ |
| Retained evidence archive | laboratory/cloudop_constellation_pilot/evidence/isolation_record_v3_archive/ |
| Archive mapping and hashes | manifest.json in that archive |

Local Git inspection established that the mechanical baseline is an ancestor of the gate/source revision. Before preservation, none of runtime/isolation's 32 files was tracked; they were ignored by the pilot's runtime/ rule. A clean source tree therefore did not preserve those records in Git.

The archive contains raw-byte copies, not revisions of historical evidence. Its manifest maps each original pilot-relative path to an archive-relative path with SHA-256 and raw Git blob identity. The archive's .gitattributes disables text normalization for retained bytes. Source references are preserved separately from the runtime copies.

Resolve the archive/evidence commit through Git history for this manifest. In the physical vault, per-note .git-source.json sidecars and CLOUDOP_PROJECTION_RECEIPT.json bind each note to its exact source commit, repository path, and SHA-256. An evidence-preservation commit and a vault-projection commit are distinct from the implementation revision and from a tested revision.

Remote publication is not claimed by these notes. Confirm remote refs separately before asserting off-device Git retention. [[CloudOp - Start Here]]
