"""Candidate DNL/GLYPH development adapter; not canonical protocol code."""
from collections import deque
from copy import deepcopy


class Denied(ValueError):
    pass


class Helm:
    """Trusted coordinator outside scripted workers; no OS isolation claim."""

    def __init__(self):
        self.routes = {("alpha", "beta"), ("beta", "alpha")}
        self.epochs = {"alpha": 1, "beta": 1}
        self.sequences = {}
        self.policy_version = 1
        self.pending = deque()
        self.events = []
        self.views = {"alpha": None, "beta": None}

    def _record(self, kind, sender, receiver, reason=None):
        self.events.append({"kind": kind, "sender": sender,
                            "receiver": receiver, "reason": reason,
                            "policy_version": self.policy_version})

    def orient(self, node, epoch):
        if node not in self.epochs or type(epoch) is not int or epoch <= self.epochs[node]:
            raise Denied("invalid_orientation")
        self.epochs[node] = epoch

    def revoke(self, sender, receiver):
        self.routes.discard((sender, receiver))
        self.policy_version += 1
        self._record("revoked", sender, receiver)

    def _validate(self, sender, receiver, packet, check_sequence):
        if sender not in self.epochs or receiver not in self.epochs:
            raise Denied("unknown_endpoint")
        if (sender, receiver) not in self.routes:
            raise Denied("route_denied")
        if not isinstance(packet, dict) or set(packet) != {"schema", "epoch", "sequence", "status"}:
            raise Denied("release_shape_denied")
        if packet["schema"] != "dnl.state.development.v0":
            raise Denied("schema_denied")
        if type(packet["epoch"]) is not int or packet["epoch"] != self.epochs[sender]:
            raise Denied("stale_epoch")
        if type(packet["sequence"]) is not int or packet["sequence"] < 1:
            raise Denied("sequence_denied")
        if packet["status"] not in ("ORIENTED", "WORKING", "READY", "BLOCKED"):
            raise Denied("status_denied")
        key = (sender, receiver, packet["epoch"])
        if check_sequence and packet["sequence"] <= self.sequences.get(key, 0):
            raise Denied("replay_or_out_of_order")

    def submit(self, sender, receiver, packet):
        # sender comes from the host's worker handle, never from packet contents.
        try:
            self._validate(sender, receiver, packet, True)
        except Denied as error:
            self._record("denied", sender, receiver, str(error))
            raise
        key = (sender, receiver, packet["epoch"])
        self.sequences[key] = packet["sequence"]
        self.pending.append((sender, receiver, deepcopy(packet)))
        self._record("admitted", sender, receiver)

    def deliver(self):
        if not self.pending:
            return None
        sender, receiver, packet = self.pending.popleft()
        try:
            # Admission is insufficient: check current route and epoch at delivery.
            self._validate(sender, receiver, packet, False)
        except Denied as error:
            self._record("delivery_denied", sender, receiver, str(error))
            return None
        self.views[receiver] = {"source": sender, "state": deepcopy(packet)}
        self._record("delivered", sender, receiver)
        return deepcopy(self.views[receiver])

    def projection(self):
        views = deepcopy(self.views)
        for receiver, view in views.items():
            if view is not None:
                view["current_epoch"] = view["state"]["epoch"] == self.epochs[view["source"]]
                view["route_active"] = (view["source"], receiver) in self.routes
        return {"adapter": "DEVELOPMENT_ONLY", "policy_version": self.policy_version,
                "views": views, "pending_count": len(self.pending),
                "events": deepcopy(self.events)}
