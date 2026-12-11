from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import compiler as c


class CompilerTests(unittest.TestCase):
    def setUp(self):
        self.source = "Review the weekly sales goal before staffing.\r\nPreserve the source of each decision.\r\n".encode()
        self.intake = c.draft_intake(self.source, "operator-notes.txt", "Operating expertise")
        self.intake.update(intended_use="Review operating practices", permitted_processing_scope=["Local compilation"],
                           permitted_result_audience=["Founder"], authorized_effort_budget={"unit": "minutes", "limit": 10})
        self.intake["source"].update(kind="OPERATOR_NOTES", author="Synthetic operator", revision="example-1")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dest = Path(self.temp.name) / "bundle"

    def test_deterministic_yaml_bundle_preserves_exact_source_bytes(self):
        packet = c.compile_bundle(self.source, self.intake, self.dest)
        self.assertEqual((self.dest / "source.txt").read_bytes(), self.source)
        self.assertEqual(c.validate_bundle(self.dest), packet)
        self.assertEqual(packet, c.compile_packet(self.source, self.intake))
        self.assertEqual(packet["authority"], "NONE")

    def test_fabricated_quote_blocks_output(self):
        self.intake["claims"][0]["evidence"][0]["quote"] = "Invented quote"
        with self.assertRaisesRegex(c.Invalid, "does not match"):
            c.compile_bundle(self.source, self.intake, self.dest)
        self.assertFalse(self.dest.exists())

    def test_changed_source_blocks_stale_intake(self):
        with self.assertRaisesRegex(c.Invalid, "digest mismatch"):
            c.compile_bundle(self.source + b"Changed", self.intake, self.dest)

    def test_paraphrase_cannot_masquerade_as_source_statement(self):
        self.intake["claims"][0]["statement"] = "Cut staffing whenever sales decline."
        with self.assertRaisesRegex(c.Invalid, "MODEL_INTERPRETATION"):
            c.compile_packet(self.source, self.intake)

    def test_interpretation_remains_separate_and_requires_review(self):
        claim = self.intake["claims"][0]
        claim.update(kind="MODEL_INTERPRETATION", statement="Sales context may inform staffing decisions.")
        packet = c.compile_packet(self.source, self.intake)
        self.assertEqual(packet["claim_candidates"][0]["kind"], "MODEL_INTERPRETATION")
        self.assertTrue(any("semantic review" in x for x in packet["hygiene"]["unresolved"]))

    def test_unsupported_claim_is_retained_in_quarantine(self):
        self.intake["claims"].append({"id": "U1", "kind": "UNSUPPORTED_CLAIM", "statement": "This doubles revenue.", "evidence": []})
        packet = c.compile_packet(self.source, self.intake)
        self.assertEqual(packet["claim_candidates"][-1]["disposition"], "QUARANTINED_UNSUPPORTED")
        self.assertEqual(packet["promotion_status"], "NOT_ADMITTED")

    def test_intake_cannot_inject_authority(self):
        self.intake["authority"] = "EXECUTE"
        with self.assertRaises(c.Invalid):
            c.compile_packet(self.source, self.intake)

    def test_missing_scope_and_invalid_budgets_block(self):
        for limit in [None, True, -1, float("inf"), float("nan")]:
            with self.subTest(limit=limit):
                intake = deepcopy(self.intake)
                intake["authorized_effort_budget"]["limit"] = limit
                with self.assertRaises(c.Invalid):
                    c.compile_packet(self.source, intake)
        self.intake["permitted_result_audience"] = []
        with self.assertRaises(c.Invalid):
            c.compile_packet(self.source, self.intake)

    def test_duplicate_claims_and_invalid_spans_block(self):
        for start in [0, True, 999]:
            with self.subTest(start=start):
                intake = deepcopy(self.intake)
                intake["claims"][0]["evidence"][0]["start_line"] = start
                with self.assertRaises(c.Invalid):
                    c.compile_packet(self.source, intake)
        self.intake["claims"].append(deepcopy(self.intake["claims"][0]))
        with self.assertRaisesRegex(c.Invalid, "duplicate claim"):
            c.compile_packet(self.source, self.intake)

    def test_json_duplicate_keys_rejected(self):
        with self.assertRaisesRegex(c.Invalid, "duplicate JSON key"):
            c.load_json(b'{"title":"one","title":"two"}')

    def test_output_directory_is_never_overwritten(self):
        c.compile_bundle(self.source, self.intake, self.dest)
        original = (self.dest / "packet.yaml").read_bytes()
        with self.assertRaisesRegex(c.Invalid, "already exists"):
            c.compile_bundle(self.source, self.intake, self.dest)
        self.assertEqual((self.dest / "packet.yaml").read_bytes(), original)

    def test_tampered_packet_fails_integrity(self):
        c.compile_bundle(self.source, self.intake, self.dest)
        with (self.dest / "packet.yaml").open("ab") as stream:
            stream.write(b"authority: EXECUTE\n")
        with self.assertRaisesRegex(c.Invalid, "digest mismatch"):
            c.validate_bundle(self.dest)

    def test_rehashed_authority_mutation_still_fails_schema(self):
        c.compile_bundle(self.source, self.intake, self.dest)
        path = self.dest / "packet.yaml"
        packet = c.yaml.safe_load(path.read_text())
        packet["authority"] = "EXECUTE"
        path.write_text(c.yaml.safe_dump(packet), encoding="utf-8")
        self._rehash_packet()
        with self.assertRaisesRegex(c.Invalid, "candidate schema"):
            c.validate_bundle(self.dest)

    def _rehash_packet(self):
        path = self.dest / "manifest.json"
        manifest = json.loads(path.read_text())
        manifest["files"]["packet.yaml"] = c.sha((self.dest / "packet.yaml").read_bytes())
        path.write_text(json.dumps(manifest), encoding="utf-8")

    def test_unsafe_yaml_and_duplicate_yaml_keys_rejected(self):
        c.compile_bundle(self.source, self.intake, self.dest)
        for payload in ["!!python/object/apply:os.system ['echo unsafe']", "title: one\ntitle: two\n"]:
            with self.subTest(payload=payload):
                (self.dest / "packet.yaml").write_text(payload, encoding="utf-8")
                self._rehash_packet()
                with self.assertRaises((c.Invalid, c.yaml.YAMLError)):
                    c.validate_bundle(self.dest)

    def test_unicode_quotes_roundtrip(self):
        source = "Founder’s note: preserve naïve assumptions — explicitly.\n".encode()
        intake = c.draft_intake(source, "unicode.txt", "Unicode")
        for key in ("intended_use", "permitted_processing_scope", "permitted_result_audience", "authorized_effort_budget"):
            intake[key] = self.intake[key]
        intake["source"]["author"] = "Synthetic source"
        c.compile_bundle(source, intake, self.dest)
        self.assertEqual(c.validate_bundle(self.dest)["claim_candidates"][0]["statement"], source.decode().strip())

    def test_cli_reports_missing_source_without_traceback(self):
        result = subprocess.run([sys.executable, c.__file__, "compile", "--source", str(self.dest / "missing.txt"),
                                 "--intake", "missing.json", "--out-dir", str(self.dest)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("ERROR:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
