import json
import tempfile
import unittest
from pathlib import Path

from kernel import Denied, Helm
from run_pilot import run, worker_packet, write_fixture


def packet(sequence=1, epoch=1):
    return {"schema": "dnl.state.development.v0", "epoch": epoch,
            "sequence": sequence, "status": "READY"}


class BoundaryTests(unittest.TestCase):
    def test_valid_state_reaches_receiver(self):
        helm = Helm()
        helm.submit("alpha", "beta", packet())
        self.assertEqual(helm.deliver()["state"]["status"], "READY")

    def test_private_field_never_enters_queue_or_log(self):
        helm = Helm()
        value = packet() | {"private": "SYNTHETIC_PRIVATE_MARKER"}
        with self.assertRaises(Denied):
            helm.submit("alpha", "beta", value)
        self.assertEqual(len(helm.pending), 0)
        self.assertNotIn("SYNTHETIC_PRIVATE_MARKER", json.dumps(helm.projection()))

    def test_identity_cannot_be_set_in_payload(self):
        with self.assertRaises(Denied):
            Helm().submit("alpha", "beta", packet() | {"sender": "beta"})

    def test_unknown_sender_and_receiver(self):
        for sender, receiver in (("unknown", "beta"), ("alpha", "unknown")):
            with self.subTest(sender=sender, receiver=receiver), self.assertRaises(Denied):
                Helm().submit(sender, receiver, packet())

    def test_route_rechecked_after_admission(self):
        helm = Helm()
        helm.submit("alpha", "beta", packet())
        helm.revoke("alpha", "beta")
        self.assertIsNone(helm.deliver())
        self.assertIsNone(helm.views["beta"])
        self.assertFalse(helm.pending)

    def test_new_submissions_rejected_after_revocation(self):
        helm = Helm()
        helm.revoke("alpha", "beta")
        with self.assertRaises(Denied):
            helm.submit("alpha", "beta", packet())

    def test_replay_and_out_of_order(self):
        helm = Helm()
        helm.submit("alpha", "beta", packet(2))
        for sequence in (1, 2):
            with self.subTest(sequence=sequence), self.assertRaises(Denied):
                helm.submit("alpha", "beta", packet(sequence))

    def test_restart_invalidates_queued_old_epoch(self):
        helm = Helm()
        helm.submit("alpha", "beta", packet())
        helm.orient("alpha", 2)
        self.assertIsNone(helm.deliver())
        with self.assertRaises(Denied):
            helm.submit("alpha", "beta", packet(2))
        helm.submit("alpha", "beta", packet(1, 2))
        self.assertEqual(helm.deliver()["state"]["epoch"], 2)

    def test_free_text_and_boolean_counters_rejected(self):
        for change in ({"status": "SYNTHETIC_PRIVATE"}, {"sequence": True}, {"epoch": True},
                       {"schema": "unknown"}, {"status": {"secret": "SYNTHETIC_PRIVATE"}}):
            with self.subTest(change=change), self.assertRaises(Denied):
                Helm().submit("alpha", "beta", packet() | change)

    def test_queue_owns_copy_of_admitted_state(self):
        helm = Helm()
        value = packet()
        helm.submit("alpha", "beta", value)
        value["status"] = "SYNTHETIC_PRIVATE"
        self.assertEqual(helm.deliver()["state"]["status"], "READY")

    def test_private_variants_preserve_full_observed_scripted_transcript(self):
        first, second = run(4, "A"), run(4, "B")
        self.assertEqual(first, second)
        self.assertNotIn("SYNTHETIC_PRIVATE", json.dumps(first))
        self.assertTrue(first["worker_processes_joined"])
        self.assertFalse(first["post_revocation_delivery"])

    def test_invalid_checkpoint_corrects_without_private_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            write_fixture(path, "SYNTHETIC_PRIVATE")
            result = worker_packet(path, 1, checkpoint="INVALID")
            self.assertEqual(result["status"], "ORIENTED")
            self.assertNotIn("SYNTHETIC_PRIVATE", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
