@echo off
REM LOCI GPU Proxy — Windows startup script
REM Run this from the loci_proxy\ folder.

REM ── Set your API key here (or export LOCI_API_KEY in your environment) ───
set LOCI_API_KEY=CHANGE_ME_BEFORE_RUNNING

REM ── Proxy port ─────────────────────────────────────────────────────────────
set LOCI_PROXY_PORT=8080

REM ── Start the proxy ─────────────────────────────────────────────────────────
echo Starting LOCI GPU Proxy on port %LOCI_PROXY_PORT% ...
python proxy.py

pause
