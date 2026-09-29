"""Minimal artifact bridge fixture for the standalone Kernel E2E suite."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    args.root.mkdir(parents=True, exist_ok=True)
    try:
        request = json.loads(sys.stdin.buffer.read())
        operation = request.get("operation")
        if operation == "health":
            response = {"ok": True, "schema": "nous.artifact-bridge/v1"}
        elif operation == "put":
            content = base64.b64decode(request["content_base64"], validate=True)
            digest = hashlib.sha256(content).hexdigest()
            (args.root / digest).write_bytes(content)
            response = {"ok": True, "digest": f"sha256:{digest}"}
        elif operation == "get":
            artifact_ref = str(request["digest"])
            digest = artifact_ref.removeprefix("sha256:")
            content = (args.root / digest).read_bytes()
            if hashlib.sha256(content).hexdigest() != digest:
                raise ValueError("evidence digest mismatch")
            response = {
                "ok": True,
                "digest": artifact_ref,
                "content_base64": base64.b64encode(content).decode("ascii"),
            }
        else:
            raise ValueError("unsupported artifact bridge operation")
    except Exception as exc:
        response = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    sys.stdout.write(json.dumps(response, sort_keys=True) + "\n")
    return 0 if response["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
