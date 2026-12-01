"""Single MCP node-sync tool contract; transport remains the daemon's concern."""

from datetime import datetime, timezone

SYNC_TOOLS = [
    {
        "name": "sync_node_status",
        "description": "Read current sync fingerprint and counters without polling.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "sync_anti_entropy",
        "description": "Read the current memory and Glassbox fingerprint.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "sync_force",
        "description": "Poll once and report the generated delta; does not confirm peer delivery.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "sync_add_peer",
        "description": "Register a peer in the daemon's sync topology.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "host": {"type": "string"},
                "port": {"type": "integer", "default": 5556, "minimum": 1, "maximum": 65535},
            },
            "required": ["host"],
        },
    },
    {
        "name": "sync_status",
        "description": "Compatibility alias for sync_node_status.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "sync_peers",
        "description": "Compatibility tool to list or register peers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["list", "add"], "default": "list"},
                "host": {"type": "string"},
                "port": {"type": "integer", "default": 5556, "minimum": 1, "maximum": 65535},
            },
        },
    },
]
SYNC_TOOL_NAMES = frozenset(tool["name"] for tool in SYNC_TOOLS)


def _peer_address(args):
    host = args.get("host")
    port = args.get("port", 5556)
    if not isinstance(host, str) or not host.strip():
        raise ValueError("host must be a nonempty string")
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("port must be an integer between 1 and 65535")
    return host.strip(), port


def canonical_sync_request(name, args):
    """Normalize equivalent requests for LoopGuard; preserve legacy response shapes."""
    if name == "sync_status":
        return "sync_node_status", args
    if name in ("sync_add_peer", "sync_peers") and isinstance(args, dict):
        if name == "sync_add_peer" or args.get("action", "list") == "add":
            return "sync_add_peer", {"host": args.get("host"), "port": args.get("port", 5556)}
    return name, args


def _sync_stats(daemon):
    stats = dict(daemon._stats)
    # Preserve historical keys, but never imply network delivery.
    stats["deltas_generated"] = stats.get("deltas_sent", 0)
    stats["glassbox_entries_generated"] = stats.get("glassbox_entries_sent", 0)
    return stats


def _poll_state(daemon):
    return {
        "last_poll_at": getattr(daemon, "_mcp_last_poll_at", None),
        "last_delta_generated_at": getattr(daemon, "_mcp_last_delta_at", None),
        "has_delta": getattr(daemon, "_mcp_last_poll_had_delta", None),
        "delta_size": getattr(daemon, "_mcp_last_poll_size", None),
        "delivery_status": "unverified",
        "last_acknowledged_at": None,
    }


def dispatch_sync_tool(name, args, daemon):
    """Return a JSON-compatible tool payload, using the caller's shared daemon."""
    if not isinstance(args, dict):
        raise ValueError("arguments must be an object")
    if name in ("sync_node_status", "sync_status"):
        return {**daemon.get_anti_entropy_state(), "stats": _sync_stats(daemon), **_poll_state(daemon)}
    if name == "sync_anti_entropy":
        return daemon.get_anti_entropy_state()
    if name == "sync_force":
        result = daemon.run_once()
        completed_at = datetime.now(timezone.utc).isoformat()
        daemon._mcp_last_poll_at = completed_at
        daemon._mcp_last_poll_had_delta = result["has_delta"]
        daemon._mcp_last_poll_size = result["delta_size"]
        if result["has_delta"]:
            daemon._mcp_last_delta_at = completed_at
        return {**result, "stats": _sync_stats(daemon), **_poll_state(daemon)}
    if name == "sync_add_peer":
        host, port = _peer_address(args)
        daemon.add_peer(host, port)
        return {"added": True, "peer": f"{host}:{port}", "total_peers": len(daemon._peers)}
    if name == "sync_peers":
        action = args.get("action", "list")
        if action == "add":
            host, port = _peer_address(args)
            daemon.add_peer(host, port)
        elif action != "list":
            raise ValueError("action must be list or add")
        return {"peers": list(daemon._peers)}
    raise ValueError("unknown sync tool")
