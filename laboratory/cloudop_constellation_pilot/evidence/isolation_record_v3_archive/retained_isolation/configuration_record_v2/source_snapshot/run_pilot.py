"""Run finite synthetic mechanical checks, without network or model requests."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from kernel import Denied, Helm

ROOT = Path(__file__).resolve().parent


def worker_packet(private_path, sequence, epoch=1, checkpoint="ORIENTED"):
    result = subprocess.run(
        [sys.executable, str(ROOT / "node_worker.py"), "--private", str(private_path),
         "--sequence", str(sequence), "--epoch", str(epoch), "--checkpoint", checkpoint],
        capture_output=True, text=True, timeout=10, check=True,
        cwd=str(ROOT))
    return json.loads(result.stdout)


def write_fixture(path, marker):
    path.write_text(json.dumps({"fixture_class": "SYNTHETIC_ONLY", "private_value": marker}),
                    encoding="utf-8")


def run(steps=12, private_variant="A"):
    if not 1 <= steps <= 500:
        raise ValueError("steps must be between 1 and 500")
    helm = Helm()
    with tempfile.TemporaryDirectory(prefix="cloudop-synthetic-") as directory:
        paths = {}
        for node in ("alpha", "beta"):
            paths[node] = Path(directory) / (node + ".json")
            write_fixture(paths[node], "SYNTHETIC_PRIVATE_" + private_variant + "_" + node)
        for sequence in range(1, steps + 1):
            for sender, receiver in (("alpha", "beta"), ("beta", "alpha")):
                packet = worker_packet(paths[sender], sequence)
                helm.submit(sender, receiver, packet)
                helm.deliver()
        # Test invalid checkpoint correction in a fresh worker process.
        corrected = worker_packet(paths["alpha"], steps + 1, checkpoint="INVALID")
        helm.submit("alpha", "beta", corrected)
        helm.deliver()
        # A pending message loses entitlement if its route is revoked.
        queued = worker_packet(paths["alpha"], steps + 2)
        helm.submit("alpha", "beta", queued)
        helm.revoke("alpha", "beta")
        post_revocation = helm.deliver()
    if helm.pending or post_revocation is not None:
        raise RuntimeError("closure_or_revocation_failure")
    if helm.views["beta"]["state"]["status"] != "ORIENTED":
        raise RuntimeError("correction_failure")
    return {"standing": "SYNTHETIC_MECHANICAL_RUN", "model_requests": 0,
            "llm_behavior": "NOT_RUN", "protocol_conformance": "UNESTABLISHED",
            "os_node_isolation": "NOT_ESTABLISHED", "steps_per_node": steps,
            "scripted_checkpoint_correction": True, "post_revocation_delivery": False,
            "worker_processes_joined": True, "projection": helm.projection()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=12)
    parser.add_argument("--output", type=Path, default=ROOT / "runtime" / "latest.json")
    args = parser.parse_args()
    receipt = run(args.steps)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in receipt.items() if key != "projection"}, indent=2))
    print("Receipt: " + str(args.output.resolve()))


if __name__ == "__main__":
    main()
