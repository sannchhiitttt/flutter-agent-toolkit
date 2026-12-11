#!/usr/bin/env python3
"""Resolve cross-platform MCP server paths, generate Antigravity plugin bundles,
and safely merge MCP configs across installed IDEs and AI coding tools."""

from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _candidate_bin_dirs() -> list[Path]:
    """Return common binary directories across Windows, macOS, and Linux."""
    home = Path.home()
    dirs: list[Path] = []

    if os.name == "nt":
        local_app_data = Path(os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local")))
        app_data = Path(os.environ.get("APPDATA", str(home / "AppData" / "Roaming")))
        dirs.extend(
            [
                home / ".local" / "bin",
                home / ".cargo" / "bin",
                local_app_data / "Pub" / "Cache" / "bin",
                home / "flutter" / "bin",
                home / "develop" / "flutter" / "bin",
                home / "fvm" / "default" / "bin",
                Path("C:/src/flutter/bin"),
                Path("C:/flutter/bin"),
                Path("C:/tools/flutter/bin"),
                Path("C:/Program Files/nodejs"),
                local_app_data / "Programs" / "nodejs",
                Path(sys.executable).parent,
                Path(sys.executable).parent / "Scripts",
            ]
        )
        for pattern in (
            str(local_app_data / "Programs" / "Python" / "Python3*" / "Scripts"),
            str(app_data / "Python" / "Python3*" / "Scripts"),
        ):
            dirs.extend(Path(p) for p in glob.glob(pattern))
    else:
        dirs.extend(
            [
                home / ".local" / "bin",
                home / ".cargo" / "bin",
                home / ".pub-cache" / "bin",
                home / "flutter" / "bin",
                home / "Develop" / "flutter" / "bin",
                home / "development" / "flutter" / "bin",
                home / "fvm" / "default" / "bin",
                Path("/opt/flutter/bin"),
                Path("/opt/homebrew/bin"),
                Path("/usr/local/bin"),
                Path(sys.executable).parent,
            ]
        )
        for p in glob.glob(str(home / "Library" / "Python" / "3.*" / "bin")):
            dirs.append(Path(p))

    seen: set[str] = set()
    unique: list[Path] = []
    for d in dirs:
        key = str(d)
        if key not in seen:
            seen.add(key)
            unique.append(d)
    return unique


def _prefer_dart_exe(resolved: str) -> str:
    """On Windows, prefer dart.exe over dart.bat when flutter/bin/cache/dart-sdk exists."""
    if os.name != "nt":
        return resolved
    path = Path(resolved)
    if path.suffix.lower() == ".bat" and path.stem.lower() == "dart":
        dart_exe = path.parent / "cache" / "dart-sdk" / "bin" / "dart.exe"
        try:
            if dart_exe.is_file():
                return str(dart_exe)
        except OSError:
            pass
    return resolved


def resolve_executable(name: str) -> str | None:
    """Find an executable across PATH and standard platform tool directories."""
    found = shutil.which(name)
    if found:
        return _prefer_dart_exe(found)

    extensions = [".exe", ".cmd", ".bat", ""] if os.name == "nt" else [""]
    for directory in _candidate_bin_dirs():
        try:
            if not directory.is_dir():
                continue
        except OSError:
            continue
        for ext in extensions:
            candidate = directory / f"{name}{ext}"
            try:
                if candidate.is_file() and (os.name == "nt" or os.access(candidate, os.X_OK)):
                    return _prefer_dart_exe(str(candidate))
            except OSError:
                continue
    return None


def _normalize_path(path_str: str) -> str:
    """Format paths with forward slashes for clean cross-platform MCP JSON configs."""
    return path_str.replace("\\", "/")


def _safe_is_dir(path: Path) -> bool:
    try:
        return path.is_dir()
    except OSError:
        return False


def _read_toolkit_version(toolkit_dir: Path) -> str:
    pkg_path = toolkit_dir / "package.json"
    try:
        data = json.loads(pkg_path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict) and data.get("version"):
            return str(data["version"])
    except Exception:
        pass
    return "1.0.0"


def build_mcp_servers(
    *,
    toolkit_dir: Path,
    evolvemem_python: str,
    evolvemem_db: Path,
    headroom_proxy_url: str = "",
    use_workspace_var: bool = True,
) -> tuple[dict[str, Any], dict[str, str | None]]:
    """Build the mcpServers dictionary with resolved executable paths."""
    resolved = {
        "dart": resolve_executable("dart"),
        "marionette_mcp": resolve_executable("marionette_mcp"),
        "graphify-mcp": resolve_executable("graphify-mcp"),
        "headroom": resolve_executable("headroom"),
    }

    dart_cmd = _normalize_path(resolved["dart"]) if resolved["dart"] else "dart"
    marionette_cmd = (
        _normalize_path(resolved["marionette_mcp"])
        if resolved["marionette_mcp"]
        else "marionette_mcp"
    )
    graphify_cmd = (
        _normalize_path(resolved["graphify-mcp"])
        if resolved["graphify-mcp"]
        else "graphify-mcp"
    )
    headroom_cmd = (
        _normalize_path(resolved["headroom"])
        if resolved["headroom"]
        else "headroom"
    )

    headroom_args = ["mcp", "serve"]
    if headroom_proxy_url.strip():
        headroom_args.extend(["--proxy-url", headroom_proxy_url.strip()])

    server_py = toolkit_dir / "tools" / "evolvemem_mcp" / "server.py"
    graph_path = "${workspaceFolder}/.graphify_ast.json" if use_workspace_var else ".graphify_ast.json"

    servers: dict[str, Any] = {
        "dart-mcp-server": {
            "command": dart_cmd,
            "args": ["mcp-server"],
        },
        "marionette_mcp": {
            "command": marionette_cmd,
            "args": [],
        },
        "graphify": {
            "command": graphify_cmd,
            "args": ["--graph", graph_path],
        },
        "evolvemem-memory": {
            "command": _normalize_path(evolvemem_python),
            "args": [
                _normalize_path(str(server_py)),
                "--db",
                _normalize_path(str(evolvemem_db)),
            ],
        },
        "headroom": {
            "command": headroom_cmd,
            "args": headroom_args,
        },
    }

    if use_workspace_var:
        for entry in servers.values():
            entry["cwd"] = "${workspaceFolder}"

    return servers, resolved


def merge_mcp_config(config_path: Path, new_servers: dict[str, Any]) -> Path | None:
    """Safely merge mcpServers into config_path without BOM, backing up any existing file."""
    config_path.parent.mkdir(parents=True, exist_ok=True)
    backup_path: Path | None = None
    existing_data: dict[str, Any] = {}

    if config_path.exists():
        raw_text = config_path.read_text(encoding="utf-8-sig")
        if raw_text.strip():
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
            backup_path = config_path.with_name(f"{config_path.name}.bak.{timestamp}")
            shutil.copy2(config_path, backup_path)
            try:
                parsed = json.loads(raw_text)
                if isinstance(parsed, dict):
                    existing_data = parsed
            except json.JSONDecodeError:
                print(
                    f"[WARNING] Existing {config_path} contained invalid JSON; backed up to {backup_path}.",
                    file=sys.stderr,
                )

    mcp_servers = existing_data.get("mcpServers")
    if not isinstance(mcp_servers, dict):
        mcp_servers = {}
    mcp_servers.update(new_servers)
    existing_data["mcpServers"] = mcp_servers

    content = json.dumps(existing_data, indent=2, ensure_ascii=False) + "\n"
    config_path.write_text(content, encoding="utf-8")
    return backup_path


def write_antigravity_plugin(
    plugin_dir: Path,
    toolkit_dir: Path,
    servers: dict[str, Any],
) -> Path | None:
    """Create/update an Antigravity plugin bundle (plugin.json + mcp_config.json)."""
    plugin_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "name": "flutter-agent-toolkit",
        "displayName": "Flutter Agent Toolkit",
        "version": _read_toolkit_version(toolkit_dir),
        "description": (
            "Flutter & Dart AI engineering suite: Dart SDK diagnostics, Marionette UI automation, "
            "Graphify AST code graph, EvolveMem persistent memory, and Headroom context compression."
        ),
        "author": {
            "name": "Sanchit Bhise",
            "url": "https://github.com/sannchhiitttt",
        },
        "homepage": "https://github.com/sannchhiitttt/flutter-agent-toolkit#readme",
        "repository": "https://github.com/sannchhiitttt/flutter-agent-toolkit",
        "suggestedPrompts": [
            "Analyze this Flutter project structure and inspect compile diagnostics",
            "Compress recent flutter test logs with Headroom and summarize failures",
            "Remember our project architecture and state management conventions",
        ],
    }
    manifest_path = plugin_dir / "plugin.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    mcp_path = plugin_dir / "mcp_config.json"
    return merge_mcp_config(mcp_path, servers)


def _detect_external_ide_configs(target_dir: Path, install_global: bool) -> list[tuple[str, Path]]:
    """Detect installed AI IDEs/clients on the system and return (label, config_path) pairs."""
    home = Path.home()
    targets: list[tuple[str, Path]] = []

    # Cursor
    if _safe_is_dir(home / ".cursor") or _safe_is_dir(target_dir / ".cursor") or resolve_executable("cursor"):
        targets.append(("Cursor (Workspace)", target_dir / ".cursor" / "mcp.json"))
        if install_global:
            targets.append(("Cursor (Global)", home / ".cursor" / "mcp.json"))

    # Windsurf
    windsurf_dir = home / ".codeium" / "windsurf"
    if _safe_is_dir(windsurf_dir) or resolve_executable("windsurf"):
        targets.append(("Windsurf (Global)", windsurf_dir / "mcp_config.json"))

    # Claude Desktop
    if os.name == "nt":
        claude_dir = Path(os.environ.get("APPDATA", str(home / "AppData" / "Roaming"))) / "Claude"
    elif sys.platform == "darwin":
        claude_dir = home / "Library" / "Application Support" / "Claude"
    else:
        claude_dir = home / ".config" / "Claude"
    if _safe_is_dir(claude_dir):
        targets.append(("Claude Desktop", claude_dir / "claude_desktop_config.json"))

    return targets


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Resolve MCP executable paths and configure installed IDEs/AI tools."
    )
    parser.add_argument("--target", required=True, help="Target Flutter workspace directory")
    parser.add_argument("--toolkit", required=True, help="Path to flutter-agent-toolkit repo")
    parser.add_argument(
        "--evolvemem-python",
        default=sys.executable,
        help="Python executable for EvolveMem MCP",
    )
    parser.add_argument(
        "--evolvemem-db",
        default=str(Path.home() / ".evolvemem" / "memories.sqlite3"),
        help="Path to EvolveMem SQLite database",
    )
    parser.add_argument(
        "--headroom-proxy-url",
        default="",
        help="Optional Headroom proxy URL (e.g. http://127.0.0.1:8787)",
    )
    parser.add_argument(
        "--global",
        dest="install_global",
        action="store_true",
        help="Register global plugin/IDE configs in user home directories",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    target_dir = Path(args.target).expanduser().resolve()
    toolkit_dir = Path(args.toolkit).expanduser().resolve()
    evolvemem_db = Path(args.evolvemem_db).expanduser().resolve()

    workspace_servers, resolved = build_mcp_servers(
        toolkit_dir=toolkit_dir,
        evolvemem_python=args.evolvemem_python,
        evolvemem_db=evolvemem_db,
        headroom_proxy_url=args.headroom_proxy_url,
        use_workspace_var=True,
    )
    portable_servers, _ = build_mcp_servers(
        toolkit_dir=toolkit_dir,
        evolvemem_python=args.evolvemem_python,
        evolvemem_db=evolvemem_db,
        headroom_proxy_url=args.headroom_proxy_url,
        use_workspace_var=False,
    )

    configured: list[tuple[str, Path]] = []

    # 1. Core workspace MCP configs (VS Code & Claude Code)
    for label, cfg in (
        ("VS Code / Copilot", target_dir / ".vscode" / "mcp.json"),
        ("Claude Code / Root .mcp.json", target_dir / ".mcp.json"),
    ):
        backup = merge_mcp_config(cfg, workspace_servers)
        if backup:
            print(f"[INFO] Backed up existing {cfg.name} to {backup}")
        configured.append((label, cfg))

    # 2. Antigravity IDE Plugin Bundle (visible in Customizations -> Plugins & MCP Servers)
    if args.install_global:
        ag_plugin_dir = Path.home() / ".gemini" / "config" / "plugins" / "flutter-agent-toolkit"
        ag_label = "Antigravity Plugin (Global)"
    else:
        ag_plugin_dir = target_dir / ".agents" / "plugins" / "flutter-agent-toolkit"
        ag_label = "Antigravity Plugin (Workspace)"
    ag_backup = write_antigravity_plugin(ag_plugin_dir, toolkit_dir, portable_servers)
    if ag_backup:
        print(f"[INFO] Backed up existing Antigravity mcp_config.json to {ag_backup}")
    configured.append((ag_label, ag_plugin_dir / "mcp_config.json"))

    # 3. Auto-detected external IDEs / AI tools
    for label, cfg in _detect_external_ide_configs(target_dir, args.install_global):
        use_ws = label.startswith("Cursor (Workspace)")
        backup = merge_mcp_config(cfg, workspace_servers if use_ws else portable_servers)
        if backup:
            print(f"[INFO] Backed up existing {cfg.name} to {backup}")
        configured.append((label, cfg))

    print("\nConfigured IDEs & AI Tools:")
    for label, path in configured:
        print(f"  [SUCCESS] {label}: {path}")

    print("\nResolved MCP Binary Paths:")
    for binary, path in resolved.items():
        status = _normalize_path(path) if path else "NOT FOUND (using bare command fallback)"
        print(f"  - {binary}: {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
