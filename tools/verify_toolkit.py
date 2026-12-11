#!/usr/bin/env python3
"""Cross-check prerequisites, resolved paths, MCP configs, skills, and server handshakes."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from configure_mcp import resolve_executable  # noqa: E402


class CheckTracker:
    """Collect and display PASS/WARN/FAIL verification checks."""

    def __init__(self) -> None:
        self.passed = 0
        self.warned = 0
        self.failed = 0

    def record(self, level: str, name: str, detail: str) -> None:
        tag = f"[{level}]"
        print(f"  {tag:<6} {name}: {detail}")
        if level == "PASS":
            self.passed += 1
        elif level == "WARN":
            self.warned += 1
        else:
            self.failed += 1


def _run_cmd(cmd: list[str], timeout: int = 8) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", f"Timed out after {timeout}s"
    except OSError as exc:
        return 127, "", str(exc)


def _mcp_initialize_probe(cmd: list[str], cwd: Path, timeout: int = 10) -> tuple[bool, str]:
    """Send a JSON-RPC MCP initialize request over stdio and verify the response."""
    init_req = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "toolkit-verifier", "version": "1.0.0"},
            },
        }
    )
    payload = init_req + "\n"
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(cwd),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        stdout, stderr = proc.communicate(input=payload, timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        return False, f"MCP initialize timed out after {timeout}s"
    except OSError as exc:
        return False, str(exc)

    for line in stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if msg.get("id") == 1 and "result" in msg:
            server_info = msg["result"].get("serverInfo", {})
            name = server_info.get("name", "unknown")
            version = server_info.get("version", "")
            label = f"{name} {version}".strip()
            return True, f"MCP initialize OK ({label})"

    err_snippet = (stderr or stdout or "no JSON-RPC response").splitlines()[0][:120]
    return False, f"MCP initialize failed: {err_snippet}"


def _resolve_config_command(command: str) -> str | None:
    path = Path(command)
    try:
        if path.is_file():
            return str(path)
    except OSError:
        pass
    return resolve_executable(command)


def _check_prerequisites(tracker: CheckTracker) -> bool:
    print("\n1. Prerequisites:")
    ver = sys.version_info
    if (ver.major, ver.minor) >= (3, 10):
        tracker.record("PASS", "Python", f"{ver.major}.{ver.minor}.{ver.micro} ({sys.executable})")
    else:
        tracker.record("FAIL", "Python", f"{ver.major}.{ver.minor}.{ver.micro} (< 3.10 required)")

    git_bin = resolve_executable("git")
    if git_bin:
        rc, out, _ = _run_cmd([git_bin, "--version"])
        tracker.record("PASS" if rc == 0 else "FAIL", "Git", out or git_bin)
    else:
        tracker.record("FAIL", "Git", "git not found in PATH")

    uv_bin = resolve_executable("uv")
    if uv_bin:
        rc, out, _ = _run_cmd([uv_bin, "--version"])
        tracker.record("PASS" if rc == 0 else "WARN", "uv", f"{out} ({uv_bin})")
    else:
        tracker.record("WARN", "uv", "not found (pip fallback used)")

    dart_bin = resolve_executable("dart")
    dart_available = False
    if dart_bin:
        rc, out, err = _run_cmd([dart_bin, "--version"])
        if rc == 0:
            dart_available = True
            tracker.record("PASS", "Dart SDK", f"{out or err} ({dart_bin})")
        else:
            tracker.record("WARN", "Dart SDK", f"found at {dart_bin} but --version failed: {err}")
    else:
        tracker.record("WARN", "Dart SDK", "not found (Flutter/Dart MCP servers require Flutter SDK)")

    npx_bin = resolve_executable("npx")
    if npx_bin:
        tracker.record("PASS", "Node/npx", npx_bin)
    else:
        tracker.record("WARN", "Node/npx", "not found (needed to install skills from skills-lock.json)")

    return dart_available


def _validate_mcp_json_file(
    tracker: CheckTracker,
    label: str,
    cfg_path: Path,
    expected: set[str],
) -> dict[str, Any] | None:
    if not cfg_path.is_file():
        tracker.record("FAIL", label, "file does not exist")
        return None

    raw_bytes = cfg_path.read_bytes()
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        tracker.record("FAIL", label, "contains UTF-8 BOM (breaks many MCP/JSON parsers)")
        return None

    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except Exception as exc:
        tracker.record("FAIL", label, f"invalid JSON: {exc}")
        return None

    servers = data.get("mcpServers")
    if not isinstance(servers, dict):
        tracker.record("FAIL", label, "missing 'mcpServers' object")
        return None

    missing = sorted(expected - set(servers.keys()))
    if missing:
        tracker.record("FAIL", label, f"missing server entries: {', '.join(missing)}")
        return None

    tracker.record("PASS", label, f"valid UTF-8 (no BOM), {len(servers)} servers configured")
    return servers


def _check_mcp_configs(
    tracker: CheckTracker, target_dir: Path, is_global: bool
) -> dict[str, Any] | None:
    print("\n2. MCP & IDE Plugin Configurations:")
    expected = {"dart-mcp-server", "marionette_mcp", "graphify", "evolvemem-memory", "headroom"}
    merged_servers: dict[str, Any] | None = None

    for rel in (".vscode/mcp.json", ".mcp.json"):
        servers = _validate_mcp_json_file(tracker, rel, target_dir / rel, expected)
        if merged_servers is None and servers is not None:
            merged_servers = servers

    ag_plugin_dir = (
        Path.home() / ".gemini" / "config" / "plugins" / "flutter-agent-toolkit"
        if is_global
        else target_dir / ".agents" / "plugins" / "flutter-agent-toolkit"
    )
    plugin_json = ag_plugin_dir / "plugin.json"
    if plugin_json.is_file():
        try:
            json.loads(plugin_json.read_bytes().decode("utf-8"))
            tracker.record("PASS", "Antigravity plugin.json", str(plugin_json))
        except Exception as exc:
            tracker.record("FAIL", "Antigravity plugin.json", f"invalid JSON: {exc}")
    else:
        tracker.record("FAIL", "Antigravity plugin.json", f"missing at {plugin_json}")

    ag_mcp = ag_plugin_dir / "mcp_config.json"
    _validate_mcp_json_file(tracker, "Antigravity mcp_config.json", ag_mcp, expected)

    for label, ext_path in (
        ("Cursor .cursor/mcp.json", target_dir / ".cursor" / "mcp.json"),
        ("Windsurf mcp_config.json", Path.home() / ".codeium" / "windsurf" / "mcp_config.json"),
    ):
        try:
            if ext_path.is_file():
                _validate_mcp_json_file(tracker, label, ext_path, expected)
        except OSError:
            pass

    return merged_servers


def _check_servers(
    tracker: CheckTracker,
    servers: dict[str, Any] | None,
    target_dir: Path,
    dart_available: bool,
) -> None:
    print("\n3. MCP Server Binaries & Health Probes:")
    if not servers:
        tracker.record("FAIL", "MCP Servers", "cannot verify servers because MCP config is missing/invalid")
        return

    toolkit_servers = {
        "dart-mcp-server",
        "marionette_mcp",
        "graphify",
        "evolvemem-memory",
        "headroom",
    }

    for name, cfg in servers.items():
        if not isinstance(cfg, dict) or not cfg.get("command"):
            tracker.record("FAIL" if name in toolkit_servers else "WARN", name, "missing 'command' field")
            continue

        raw_cmd = str(cfg["command"])
        resolved_cmd = _resolve_config_command(raw_cmd)
        args = [str(a).replace("${workspaceFolder}", str(target_dir)) for a in cfg.get("args", [])]

        if not resolved_cmd:
            if name not in toolkit_servers:
                tracker.record("WARN", name, f"pre-existing non-toolkit executable not found: {raw_cmd}")
                continue
            level = "WARN" if (name in ("dart-mcp-server", "marionette_mcp") and not dart_available) else "FAIL"
            tracker.record(level, name, f"executable not found: {raw_cmd}")
            continue

        if name == "evolvemem-memory":
            server_script = Path(args[0]) if args else None
            if not server_script or not server_script.is_file():
                tracker.record("FAIL", name, f"server script missing: {server_script}")
                continue
            ok, detail = _mcp_initialize_probe([resolved_cmd, *args], cwd=target_dir)
            tracker.record("PASS" if ok else "FAIL", name, f"{resolved_cmd} -> {detail}")
        elif name == "headroom":
            rc, ver_out, ver_err = _run_cmd([resolved_cmd, "--version"], timeout=10)
            if rc != 0:
                tracker.record("FAIL", name, f"{resolved_cmd} --version failed: {ver_err or ver_out}")
                continue
            ok, detail = _mcp_initialize_probe([resolved_cmd, *args], cwd=target_dir, timeout=15)
            if ok:
                tracker.record("PASS", name, f"{ver_out} | {detail}")
            else:
                # Fallback to CLI subcommand help if stdio probe timed out on slow cold start
                rc_help, _, help_err = _run_cmd([resolved_cmd, "mcp", "serve", "--help"], timeout=8)
                if rc_help == 0:
                    tracker.record("WARN", name, f"{ver_out} | CLI ready, stdio probe note: {detail}")
                else:
                    tracker.record("FAIL", name, f"{detail} | {help_err}")
        elif name == "graphify":
            rc, out, err = _run_cmd([resolved_cmd, "--help"], timeout=8)
            tracker.record(
                "PASS" if rc == 0 else "FAIL",
                name,
                f"executable OK ({resolved_cmd})" if rc == 0 else f"failed: {err or out}",
            )
        elif name == "dart-mcp-server":
            ok, detail = _mcp_initialize_probe([resolved_cmd, *args], cwd=target_dir, timeout=10)
            if ok:
                tracker.record("PASS", name, f"{resolved_cmd} -> {detail}")
            else:
                rc, out, err = _run_cmd([resolved_cmd, "--version"], timeout=8)
                tracker.record(
                    "PASS" if rc == 0 else "FAIL",
                    name,
                    f"dart SDK ready ({out or err})" if rc == 0 else f"failed: {err or out or detail}",
                )
        elif name == "marionette_mcp":
            ok, detail = _mcp_initialize_probe([resolved_cmd, *args], cwd=target_dir, timeout=10)
            if ok:
                tracker.record("PASS", name, f"{resolved_cmd} -> {detail}")
            else:
                rc, out, err = _run_cmd([resolved_cmd, "--help"], timeout=8)
                if rc == 0:
                    tracker.record("PASS", name, f"executable OK ({resolved_cmd})")
                else:
                    tracker.record("WARN" if not dart_available else "FAIL", name, f"{err or out or detail}")
        else:
            tracker.record("PASS", name, f"executable found ({resolved_cmd})")


def _check_skills(tracker: CheckTracker, target_dir: Path, is_global: bool) -> None:
    print("\n4. Agent Skills Deployment:")
    base = Path.home() if is_global else target_dir
    skill_roots = [base / ".gemini" / "skills", base / ".claude" / "skills", base / ".agents" / "skills"]
    found_skills: set[str] = set()
    existing_dirs = 0

    for root in skill_roots:
        try:
            if root.is_dir():
                existing_dirs += 1
                for skill_md in root.glob("*/SKILL.md"):
                    found_skills.add(skill_md.parent.name)
        except OSError:
            continue

    if found_skills:
        tracker.record(
            "PASS",
            "Deployed Skills",
            f"{len(found_skills)} unique skill(s) across {existing_dirs} agent dir(s)",
        )
    else:
        tracker.record(
            "WARN",
            "Deployed Skills",
            "no SKILL.md directories found (install Node.js/npx and run 'npx skills install' if needed)",
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify Flutter Agent Toolkit installation.")
    parser.add_argument("--target", required=True, help="Target Flutter project directory")
    parser.add_argument("--toolkit", required=True, help="Path to flutter-agent-toolkit repository")
    parser.add_argument("--global-skills", action="store_true", help="Check global skill directories")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    target_dir = Path(args.target).expanduser().resolve()
    _ = Path(args.toolkit).expanduser().resolve()

    print("============================================================")
    print("  Flutter Agent Toolkit — System & MCP Verification")
    print("============================================================")
    print(f"  Target Workspace: {target_dir}")

    tracker = CheckTracker()
    dart_available = _check_prerequisites(tracker)
    servers = _check_mcp_configs(tracker, target_dir, args.global_skills)
    _check_servers(tracker, servers, target_dir, dart_available)
    _check_skills(tracker, target_dir, args.global_skills)

    print("\n------------------------------------------------------------")
    print(f"  Summary: PASS={tracker.passed} | WARN={tracker.warned} | FAIL={tracker.failed}")
    print("------------------------------------------------------------")
    return 1 if tracker.failed > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
