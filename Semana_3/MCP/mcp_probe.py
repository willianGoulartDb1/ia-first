#!/usr/bin/env python3
"""MCP connection probe utility.

Supports two quick checks:
- `sse`: checks if an HTTP/SSE endpoint is reachable.
- `stdio`: checks if an MCP stdio command starts successfully.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class ProbeResult:
    ok: bool
    mode: str
    message: str
    details: dict


def probe_sse(url: str, timeout: int) -> ProbeResult:
    request = urllib.request.Request(url=url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = getattr(response, "status", None)
            content_type = response.headers.get("Content-Type")
            return ProbeResult(
                ok=True,
                mode="sse",
                message="Endpoint HTTP acessivel.",
                details={
                    "url": url,
                    "status": status,
                    "content_type": content_type,
                },
            )
    except urllib.error.HTTPError as exc:
        return ProbeResult(
            ok=False,
            mode="sse",
            message="Endpoint respondeu com erro HTTP.",
            details={"url": url, "status": exc.code, "reason": str(exc.reason)},
        )
    except urllib.error.URLError as exc:
        return ProbeResult(
            ok=False,
            mode="sse",
            message="Falha ao conectar no endpoint.",
            details={"url": url, "reason": str(exc.reason)},
        )


def probe_stdio(command: str, startup_wait: float) -> ProbeResult:
    if not command or not command.strip():
        return ProbeResult(
            ok=False,
            mode="stdio",
            message="Comando stdio vazio.",
            details={"command": command},
        )

    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.PIPE,
            text=True,
            shell=True,
        )
    except OSError as exc:
        return ProbeResult(
            ok=False,
            mode="stdio",
            message="Falha ao iniciar processo MCP stdio.",
            details={"command": command, "error": str(exc)},
        )

    time.sleep(startup_wait)

    if process.poll() is None:
        process.terminate()
        try:
            process.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate(timeout=3)

        return ProbeResult(
            ok=True,
            mode="stdio",
            message="Processo MCP stdio iniciou com sucesso.",
            details={"command": command},
        )

    _, stderr = process.communicate(timeout=3)
    stderr = (stderr or "").strip()

    return ProbeResult(
        ok=False,
        mode="stdio",
        message="Processo MCP stdio encerrou antes do esperado.",
        details={"command": command, "return_code": process.returncode, "stderr": stderr},
    )


def probe_obsidian(
    transport: str,
    timeout: int,
    startup_wait: float,
    url: str | None,
    command: str | None,
    vault_path: str | None,
) -> ProbeResult:
    if transport == "sse":
        if not url:
            return ProbeResult(
                ok=False,
                mode="obsidian",
                message="Para Obsidian via SSE, informe --url.",
                details={"transport": transport, "vault_path": vault_path},
            )

        base = probe_sse(url=url, timeout=timeout)
        base.mode = "obsidian"
        base.details["transport"] = transport
        base.details["vault_path"] = vault_path
        return base

    if not command:
        return ProbeResult(
            ok=False,
            mode="obsidian",
            message="Para Obsidian via stdio, informe --command.",
            details={"transport": transport, "vault_path": vault_path},
        )

    base = probe_stdio(command=command, startup_wait=startup_wait)
    base.mode = "obsidian"
    base.details["transport"] = transport
    base.details["vault_path"] = vault_path
    return base


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simple MCP connection probe")
    subparsers = parser.add_subparsers(dest="mode", required=True)

    sse_parser = subparsers.add_parser("sse", help="Probe HTTP/SSE MCP endpoint")
    sse_parser.add_argument("--url", required=True, help="MCP endpoint URL")
    sse_parser.add_argument("--timeout", type=int, default=10, help="Timeout in seconds")

    stdio_parser = subparsers.add_parser("stdio", help="Probe MCP stdio command")
    stdio_parser.add_argument("--command", required=True, help="Command to start MCP stdio server")
    stdio_parser.add_argument(
        "--startup-wait",
        type=float,
        default=1.5,
        help="How many seconds to wait before checking process state",
    )

    obsidian_parser = subparsers.add_parser("obsidian", help="Probe focused on Obsidian MCP")
    obsidian_parser.add_argument(
        "--transport",
        choices=["sse", "stdio"],
        default="sse",
        help="Transport used by the Obsidian MCP server",
    )
    obsidian_parser.add_argument("--url", help="Obsidian MCP SSE URL")
    obsidian_parser.add_argument("--command", help="Command to start Obsidian MCP in stdio mode")
    obsidian_parser.add_argument("--vault-path", help="Vault path (metadata only for reporting)")
    obsidian_parser.add_argument("--timeout", type=int, default=10, help="SSE timeout in seconds")
    obsidian_parser.add_argument(
        "--startup-wait",
        type=float,
        default=1.5,
        help="Stdio startup wait in seconds",
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])

    if args.mode == "sse":
        result = probe_sse(url=args.url, timeout=args.timeout)
    elif args.mode == "stdio":
        result = probe_stdio(command=args.command, startup_wait=args.startup_wait)
    else:
        result = probe_obsidian(
            transport=args.transport,
            timeout=args.timeout,
            startup_wait=args.startup_wait,
            url=args.url,
            command=args.command,
            vault_path=args.vault_path,
        )

    print(
        json.dumps(
            {
                "ok": result.ok,
                "mode": result.mode,
                "message": result.message,
                "details": result.details,
            },
            ensure_ascii=True,
            indent=2,
        )
    )
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())



