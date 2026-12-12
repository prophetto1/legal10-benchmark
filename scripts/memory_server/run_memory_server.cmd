@echo off
setlocal

REM Run the Legal-10 Memory MCP Server (Streamable HTTP) from repo root.
cd /d "%~dp0\..\.."

py -m website.backend.memory_server --host 127.0.0.1 --port 8765 --memory website/backend/memory-backups/0123/memory.merged.jsonl
