# Business expertise compiler — 0.1.0

Turn submitted business notes and an explicit claim selection into a source-linked YAML packet for Digisleuth review. The bundle preserves the exact submitted source, intake, packet and a hash manifest. It runs locally with Python 3.10+ and PyYAML 6.0.3, without API calls or per-run model charges.

This is a working candidate-packet compiler. It has not been integrated with a Digisleuth runtime or admitted registry schema. It does not decide claim truth or authorize operations.

## Use

From the repository root, run `python -m pip install -r products/expertise_compiler/requirements.txt` if PyYAML is absent. Laine-Brain2 already has the pinned version.

Run the example through VS Code's **Terminal → Run Task → Expertise: compile example**, then **Expertise: validate example**. The output appears in `products/expertise_compiler/build/example-v0.1/`. Existing output directories are refused; choose a new version directory for another build.

```powershell
python products/expertise_compiler/compiler.py draft --source my-notes.txt --title "My business expertise" --output my-intake.json
```

Review the intake. Supply the source author, intended use, permitted processing scope, audience and effort budget. The draft copies each nonempty source line into a literal candidate; it performs no semantic extraction. Revise claim types and retain exact line quotations.

```powershell
python products/expertise_compiler/compiler.py compile --source my-notes.txt --intake my-intake.json --out-dir products/expertise_compiler/build/my-packet-v1
python products/expertise_compiler/compiler.py validate --bundle products/expertise_compiler/build/my-packet-v1
python -m unittest discover -s products/expertise_compiler/tests -v
```

## Evidence and interpretation

| Claim type | Requirement | Result |
| --- | --- | --- |
| SOURCE_STATEMENT | Statement equals an exact cited source span | Review required; source presence does not establish truth |
| OPERATOR_STATED_PRACTICE | Same quotation check; caller declares OPERATOR_NOTES source kind | Review required; authorship remains unauthenticated |
| MODEL_INTERPRETATION | Exact evidence span plus separately labeled interpretation | Semantic review remains unresolved |
| UNSUPPORTED_CLAIM | No purported evidence | Retained with QUARANTINED_UNSUPPORTED disposition |

Line numbers are 1-based. Quotes use LF-normalized full source lines; source hashing and preservation use the original bytes, including CRLF. JSON intake rejects duplicate keys and non-finite values. YAML validation uses a safe loader and rejects duplicate mapping keys. Input and claim counts have explicit limits.

Every packet has AWAITING_REVIEW status, authority NONE, canon_effect NONE and promotion_status NOT_ADMITTED. Scope, audience, author and effort-budget values are supplied declarations, not an implemented access-control or budget system. Hashes detect differences relative to the supplied records; they are not digital signatures or independent attestations. Source code is identified by its SHA-256 digest.

## Build memory

Commit source before recording a build:

```powershell
python products/expertise_compiler/witness_build.py --out-dir products/expertise_compiler/evidence/run-001
```

This records the Git revision, source hashes, interpreter/dependency versions, each command's exit status and raw stdout/stderr, plus a compiled/validated synthetic example. A failing step blocks later steps and remains recorded as a failure. The source and Git revision are checked again after the run. The result is local build evidence, not independent reproduction or architecture-wide conformance.

Commit the resulting evidence separately from source, then project a linked witness into Obsidian. Future runs use new directories; retain failed runs as well as successful ones. Never label a remembered success as evidence for a changed implementation.

## Lineage

CRBRY provides the historical organizing pattern: Crystallize → Run Hygiene → BIOS Extract → Return → YAML. The expansion was recovered from historical conversation; this product does not replace or claim complete conformance to an independently recovered universal CRBRY schema.

Sources read for bounded requirements:

- DIGISLEUTH_BMIMS_HCA_HCE_CRBRY_v0.1.yaml, revision 0.1.1, saved-file version 1, Library ID `libfile_ad8c57c359c88191835d6c772cd8aa3b`: source recovery, hygiene, separate standing and authority. Its BMIMS/HCA/HCE subject matter is not adopted as business-compiler mechanics.
- BIOS_Publication_Company_Harness_v0.1_candidate.md, saved-file version 0, Library ID `libfile_fde3_f-d095d5d28d848191afe4f8219ca09989_73504a6441b08191bb4201b4861a9f1d`, workflow section: explicit source, intended use, processing scope, audience and effort budget.
- Founder selection on 10 December 2026: business expertise → Digisleuth YAML compiler as the first active IDE product.

The new packet and witness formats are product-level v0.1 candidates. Menger instruments, KMR, frozen experimental states and ratification standing are outside this product change.

## Next increment

Build a small intake/review interface over this compiler, then evaluate model-assisted extraction against source-grounded fixtures. Replit can host a review interface and Airtable can index packet/review metadata once the relevant account capability and scope are verified. Both remain planned integrations.
