"""Zero-dependency stdio-to-Streamable-HTTP MCP bridge for XTikAPI."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from typing import List, Optional

DEFAULT_MCP_URL = "https://xtikapi.com/v1/mcp"


def _extract_sse_data(body: str) -> List[str]:
    events: List[str] = []
    data_lines: List[str] = []
    for raw in body.splitlines():
        if raw.startswith("data:"):
            data_lines.append(raw[5:].lstrip())
        elif raw == "" and data_lines:
            joined = "\n".join(data_lines).strip()
            if joined and joined != "[DONE]":
                events.append(joined)
            data_lines = []
    if data_lines:
        joined = "\n".join(data_lines).strip()
        if joined and joined != "[DONE]":
            events.append(joined)
    return events


class McpBridge:
    def __init__(self, api_key: Optional[str] = None, endpoint: Optional[str] = None) -> None:
        self.api_key = (api_key if api_key is not None else os.environ.get("XTIKAPI_API_KEY", "")).strip()
        self.endpoint = (endpoint or os.environ.get("XTIKAPI_MCP_URL") or DEFAULT_MCP_URL).strip()
        self.session_id: Optional[str] = None

    def forward(self, raw_line: str) -> List[str]:
        try:
            msg = json.loads(raw_line)
        except json.JSONDecodeError:
            return [json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})]

        has_id = isinstance(msg, dict) and "id" in msg and msg["id"] is not None
        if not self.api_key:
            if not has_id:
                return []
            return [
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": msg["id"],
                        "error": {
                            "code": -32001,
                            "message": "XTIKAPI_API_KEY is not set. Get a key at https://xtikapi.com/settings/apikeys",
                        },
                    }
                )
            ]

        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "xtikapi-mcp-py/0.1.0",
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id

        req = urllib.request.Request(self.endpoint, data=raw_line.encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                next_sid = resp.headers.get("Mcp-Session-Id")
                if next_sid:
                    self.session_id = next_sid
                if resp.status in (202, 204):
                    return []
                content_type = resp.headers.get("Content-Type", "")
                body = resp.read().decode("utf-8", errors="replace")
                if "text/event-stream" in content_type:
                    return _extract_sse_data(body)
                return [body.strip()] if body.strip() else []
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            if body.strip().startswith("{"):
                return [body.strip()]
            if not has_id:
                return []
            return [
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": msg["id"],
                        "error": {"code": -32000, "message": f"HTTP {exc.code}: {body or exc.reason}"},
                    }
                )
            ]
        except Exception as exc:
            if not has_id:
                return []
            return [
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": msg["id"],
                        "error": {"code": -32603, "message": f"Failed to reach {self.endpoint}: {exc}"},
                    }
                )
            ]


def main() -> None:
    if any(arg in ("-h", "--help") for arg in sys.argv[1:]):
        sys.stderr.write(
            "xtikapi-mcp — Stdio MCP bridge to https://xtikapi.com/v1/mcp\n"
            "Usage: XTIKAPI_API_KEY=dk_your_key uvx xtikapi-mcp\n"
        )
        return
    bridge = McpBridge()
    for line in sys.stdin:
        trimmed = line.strip()
        if not trimmed:
            continue
        for out in bridge.forward(trimmed):
            sys.stdout.write(out + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
