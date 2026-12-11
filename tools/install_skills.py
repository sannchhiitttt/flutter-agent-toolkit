#!/usr/bin/env python3
"""Deploy local toolkit skills or install curated skills from skills-lock.json."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from configure_mcp import resolve_executable  # noqa: E402


def _copy_local_skills(toolkit_dir: Path, target_dirs: list[Path]) -> int:
    """Copy bundled skill directories if present in toolkit_dir/skills."""
    copied = 0
    for category in ("flutter", "design", "seo"):
        src_dir = toolkit_dir / "skills" / category
        if not src_dir.is_dir():
            continue
        for item in src_dir.iterdir():
            if not item.is_dir():
                continue
            for dest_root in target_dirs:
                dest_root.mkdir(parents=True, exist_ok=True)
                dest = dest_root / item.name
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(item, dest)
            copied += 1
    return copied


def _install_from_lockfile(
    lock_path: Path, target_dir: Path, *, install_global: bool
) -> int:
    """Install skills listed in skills-lock.json using the npx skills CLI."""
    npx_bin = resolve_executable("npx")
    if not npx_bin:
        print(
            "[WARNING] 'npx' (Node.js) not found. Skipping remote skills-lock.json install.\n"
            "          Install Node.js and run 'npx -y skills add <source> --skill <name> -y' later.",
            file=sys.stderr,
        )
        return 0

    data = json.loads(lock_path.read_text(encoding="utf-8-sig"))
    skills = data.get("skills", {})
    if not isinstance(skills, dict) or not skills:
        return 0

    by_source: dict[str, list[str]] = defaultdict(list)
    for name, meta in skills.items():
        if isinstance(meta, dict) and meta.get("source"):
            by_source[str(meta["source"])].append(str(name))

    installed = 0
    for source, names in by_source.items():
        cmd = [npx_bin, "-y", "skills", "add", source, "--skill", *names, "-y"]
        if install_global:
            cmd.append("-g")
        print(f"[INFO] Installing skills from {source}: {', '.join(names)}")
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(target_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
            )
            if proc.returncode == 0:
                installed += len(names)
            else:
                err = (proc.stderr or proc.stdout or "").strip().splitlines()
                msg = err[-1] if err else f"exit code {proc.returncode}"
                print(
                    f"[WARNING] Could not install skills from {source}: {msg}",
                    file=sys.stderr,
                )
        except Exception as exc:
            print(
                f"[WARNING] Failed running skills CLI for {source}: {exc}",
                file=sys.stderr,
            )
    return installed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Deploy Flutter Agent Toolkit skills.")
    parser.add_argument("--target", required=True, help="Target Flutter project directory")
    parser.add_argument("--toolkit", required=True, help="Path to flutter-agent-toolkit repo")
    parser.add_argument("--global", dest="install_global", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    target_dir = Path(args.target).expanduser().resolve()
    toolkit_dir = Path(args.toolkit).expanduser().resolve()
    base = Path.home() if args.install_global else target_dir

    target_dirs = [
        base / ".gemini" / "skills",
        base / ".claude" / "skills",
        base / ".agents" / "skills",
    ]

    copied = _copy_local_skills(toolkit_dir, target_dirs)
    if copied > 0:
        print(f"[SUCCESS] Copied {copied} bundled skill(s) to agent directories.")

    lock_path = toolkit_dir / "skills-lock.json"
    if copied == 0 and lock_path.is_file():
        count = _install_from_lockfile(
            lock_path, target_dir, install_global=args.install_global
        )
        if count > 0:
            print(f"[SUCCESS] Installed {count} skill(s) from skills-lock.json.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
