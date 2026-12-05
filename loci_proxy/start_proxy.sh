#!/usr/bin/env bash
# LOCI GPU Proxy — Linux/macOS startup script
# Run from the loci_proxy/ folder.

export LOCI_API_KEY="${LOCI_API_KEY:-CHANGE_ME_BEFORE_RUNNING}"
export LOCI_PROXY_PORT="${LOCI_PROXY_PORT:-8080}"

echo "Starting LOCI GPU Proxy on port $LOCI_PROXY_PORT ..."
python proxy.py
