"""CPU-only synthetic synchronization contract tests; no DB, sockets or GPUs."""

import json
from datetime import datetime

import pytest

from loci_engine.sync_rpc import (
    SYNC_TOOLS, SYNC_TOOL_NAMES, canonical_sync_request, dispatch_sync_tool,
)


class FakeDaemon:
    def __init__(self):
        self._stats = {"deltas_sent": 0}
        self._peers = []
        self.polls = 0

    def get_anti_entropy_state(self):
        return {"node_id": "synthetic", "merkle_root": "fixture", "item_count": 2}

    def run_once(self):
        self.polls += 1
        self._stats["deltas_sent"] += 1
        return {"has_delta": True, "delta_size": 32, "stats": dict(self._stats)}

    def add_peer(self, host, port):
        self._peers.append((host, port))


def test_every_advertised_sync_tool_dispatches():
    daemon = FakeDaemon()
    assert len(SYNC_TOOLS) == len(SYNC_TOOL_NAMES) == 6
    for name in SYNC_TOOL_NAMES:
        args = {"host": "synthetic.invalid"} if name == "sync_add_peer" else {}
        assert isinstance(json.dumps(dispatch_sync_tool(name, args, daemon)), str)


def test_status_alias_is_read_only_and_returns_independent_stats():
    daemon = FakeDaemon()
    status = dispatch_sync_tool("sync_node_status", {}, daemon)
    assert status == dispatch_sync_tool("sync_status", {}, daemon)
    assert status["merkle_root"] == "fixture"
    status["stats"]["deltas_sent"] = 99
    assert daemon._stats["deltas_sent"] == daemon.polls == 0
    assert dispatch_sync_tool("sync_anti_entropy", {}, daemon)["item_count"] == 2
    assert daemon.polls == 0


def test_force_polls_once_and_status_observes_same_daemon():
    daemon = FakeDaemon()
    assert dispatch_sync_tool("sync_force", {}, daemon)["has_delta"]
    assert daemon.polls == 1
    assert dispatch_sync_tool("sync_status", {}, daemon)["stats"]["deltas_sent"] == 1


def test_modern_and_legacy_peer_operations_share_topology():
    daemon = FakeDaemon()
    dispatch_sync_tool("sync_add_peer", {"host": "one.invalid"}, daemon)
    dispatch_sync_tool("sync_peers", {"action": "add", "host": "two.invalid", "port": 5557}, daemon)
    assert dispatch_sync_tool("sync_peers", {}, daemon) == {
        "peers": [("one.invalid", 5556), ("two.invalid", 5557)]
    }
    assert daemon.polls == 0


@pytest.mark.parametrize("args", [{}, {"host": " "}, {"host": 1}, {"host": "x", "port": 0},
                                  {"host": "x", "port": 65536}, {"host": "x", "port": True},
                                  {"host": "x", "port": "5556"}])
def test_invalid_peer_arguments_do_not_mutate(args):
    daemon = FakeDaemon()
    with pytest.raises(ValueError):
        dispatch_sync_tool("sync_add_peer", args, daemon)
    assert daemon._peers == []


@pytest.mark.parametrize("name,args", [("sync_peers", {"action": "delete"}),
                                       ("sync_peers", {"action": "add"}),
                                       ("sync_force", []), ("unknown", {})])
def test_invalid_request_does_not_mutate(name, args):
    daemon = FakeDaemon()
    with pytest.raises(ValueError):
        dispatch_sync_tool(name, args, daemon)
    assert daemon.polls == 0 and daemon._peers == []


def test_poll_timestamps_are_separate_from_source_time_and_acknowledgement():
    daemon = FakeDaemon()
    before = dispatch_sync_tool("sync_status", {}, daemon)
    assert before["last_poll_at"] is None and before["has_delta"] is None
    force = dispatch_sync_tool("sync_force", {}, daemon)
    status = dispatch_sync_tool("sync_node_status", {}, daemon)
    assert datetime.fromisoformat(force["last_poll_at"]).utcoffset().total_seconds() == 0
    assert status["last_delta_generated_at"] == force["last_poll_at"]
    assert status["last_acknowledged_at"] is None
    assert status["delivery_status"] == "unverified"
    assert status["stats"]["deltas_generated"] == 1
    assert daemon.polls == 1


def test_legacy_aliases_share_loopguard_identity():
    assert canonical_sync_request("sync_status", {}) == ("sync_node_status", {})
    assert canonical_sync_request("sync_peers", {"action": "add", "host": "x"}) == (
        canonical_sync_request("sync_add_peer", {"host": "x", "port": 5556})
    )


def test_empty_poll_preserves_last_generated_time():
    daemon = FakeDaemon()
    first = dispatch_sync_tool("sync_force", {}, daemon)
    daemon.run_once = lambda: {"has_delta": False, "delta_size": 0}
    second = dispatch_sync_tool("sync_force", {}, daemon)
    assert second["has_delta"] is False and second["delta_size"] == 0
    assert second["last_delta_generated_at"] == first["last_delta_generated_at"]
    assert second["last_acknowledged_at"] is None
