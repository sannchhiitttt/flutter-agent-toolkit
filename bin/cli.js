#!/usr/bin/env node
"use strict";

const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const PACKAGE_ROOT = path.resolve(__dirname, "..");
const PERSISTENT_HOME = path.join(os.homedir(), ".flutter-agent-toolkit");

const SYNC_ENTRIES = [
  "tools",
  "templates",
  "install.sh",
  "install.ps1",
  "uninstall.sh",
  "uninstall.ps1",
  "skills-lock.json",
  "LICENSE",
  "README.md",
];

function readPackageVersion() {
  try {
    const pkgPath = path.join(PACKAGE_ROOT, "package.json");
    const pkg = JSON.parse(fs.readFileSync(pkgPath, "utf8"));
    return pkg.version || "1.0.0";
  } catch {
    return "1.0.0";
  }
}

function printHelp() {
  console.log(`
Flutter Agent Toolkit CLI (v${readPackageVersion()})

Usage:
  npx github:sannchhiitttt/flutter-agent-toolkit [OPTIONS]
  npx flutter-agent-toolkit [OPTIONS]

Options:
  --target <dir>              Target Flutter project directory (default: current directory)
  --global                    Install skills globally into user agent directories
  --headroom-proxy-url <url>  Optional Headroom proxy URL (e.g. http://127.0.0.1:8787)
  --verify                    Cross-check prerequisites, MCP paths, JSON, and server health
  --uninstall                 Uninstall toolkit MCP servers and wrappers
  --proxy [port]              Launch the local Headroom compression proxy (default port: 8787)
  --sync                      Force syncing toolkit assets to ~/.flutter-agent-toolkit
  -y, --yes                   Run in non-interactive mode
  -v, --version               Print CLI version
  -h, --help                  Show this help message
`);
}

function parseArgs(argv) {
  const opts = {
    target: process.cwd(),
    global: false,
    headroomProxyUrl: "",
    verify: false,
    uninstall: false,
    proxy: false,
    proxyPort: 8787,
    sync: false,
    yes: false,
    help: false,
    version: false,
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "-h" || arg === "--help") {
      opts.help = true;
    } else if (arg === "-v" || arg === "--version") {
      opts.version = true;
    } else if (arg === "--global") {
      opts.global = true;
    } else if (arg === "--verify") {
      opts.verify = true;
    } else if (arg === "--uninstall") {
      opts.uninstall = true;
    } else if (arg === "--sync") {
      opts.sync = true;
    } else if (arg === "-y" || arg === "--yes") {
      opts.yes = true;
    } else if (arg === "--target") {
      const val = argv[i + 1];
      if (!val || val.startsWith("-")) {
        console.error("[ERROR] --target requires a directory path.");
        process.exit(1);
      }
      opts.target = path.resolve(val);
      i += 1;
    } else if (arg === "--headroom-proxy-url") {
      const val = argv[i + 1];
      if (!val || val.startsWith("-")) {
        console.error("[ERROR] --headroom-proxy-url requires a URL.");
        process.exit(1);
      }
      opts.headroomProxyUrl = val;
      i += 1;
    } else if (arg === "--proxy") {
      opts.proxy = true;
      const next = argv[i + 1];
      if (next && /^\d+$/.test(next)) {
        opts.proxyPort = Number(next);
        i += 1;
      }
    } else {
      console.error(`[ERROR] Unknown option: ${arg}`);
      printHelp();
      process.exit(1);
    }
  }

  return opts;
}

function isEphemeralPackageLocation() {
  const normalized = PACKAGE_ROOT.replace(/\\/g, "/");
  return normalized.includes("/_npx/") || normalized.includes("/node_modules/");
}

function syncToolkitToHome() {
  fs.mkdirSync(PERSISTENT_HOME, { recursive: true });
  for (const entry of SYNC_ENTRIES) {
    const src = path.join(PACKAGE_ROOT, entry);
    const dest = path.join(PERSISTENT_HOME, entry);
    if (!fs.existsSync(src)) {
      continue;
    }
    fs.cpSync(src, dest, { recursive: true, force: true });
  }

  if (process.platform !== "win32") {
    const executables = [
      path.join(PERSISTENT_HOME, "install.sh"),
      path.join(PERSISTENT_HOME, "uninstall.sh"),
      path.join(PERSISTENT_HOME, "tools", "headroom", "start-proxy.sh"),
      path.join(PERSISTENT_HOME, "tools", "configure_mcp.py"),
      path.join(PERSISTENT_HOME, "tools", "install_skills.py"),
      path.join(PERSISTENT_HOME, "tools", "verify_toolkit.py"),
    ];
    for (const file of executables) {
      if (fs.existsSync(file)) {
        fs.chmodSync(file, 0o755);
      }
    }
  }
}

function resolveToolkitRoot(forceSync) {
  if (forceSync || isEphemeralPackageLocation()) {
    console.log(`[INFO] Syncing toolkit runtime files to ${PERSISTENT_HOME}...`);
    syncToolkitToHome();
    return PERSISTENT_HOME;
  }
  return PACKAGE_ROOT;
}

function runCommand(command, args, cwd) {
  const result = spawnSync(command, args, {
    cwd,
    stdio: "inherit",
    shell: false,
  });

  if (result.error) {
    console.error(`[ERROR] Failed to launch '${command}': ${result.error.message}`);
    process.exit(1);
  }
  process.exit(result.status === null ? 1 : result.status);
}

function runWindows(toolkitRoot, opts) {
  const ps = "powershell.exe";
  if (opts.uninstall) {
    const script = path.join(toolkitRoot, "uninstall.ps1");
    runCommand(ps, ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script], toolkitRoot);
    return;
  }

  if (opts.proxy) {
    const script = path.join(toolkitRoot, "tools", "headroom", "start-proxy.ps1");
    runCommand(
      ps,
      ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, "-Port", String(opts.proxyPort)],
      toolkitRoot
    );
    return;
  }

  const script = path.join(toolkitRoot, "install.ps1");
  const args = ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, "-Target", opts.target];
  if (opts.global) args.push("-Global");
  if (opts.headroomProxyUrl) args.push("-HeadroomProxyUrl", opts.headroomProxyUrl);
  if (opts.verify) args.push("-Verify");
  if (opts.yes) args.push("-Yes");

  runCommand(ps, args, toolkitRoot);
}

function runPosix(toolkitRoot, opts) {
  const shell = "bash";
  if (opts.uninstall) {
    const script = path.join(toolkitRoot, "uninstall.sh");
    runCommand(shell, [script], toolkitRoot);
    return;
  }

  if (opts.proxy) {
    const script = path.join(toolkitRoot, "tools", "headroom", "start-proxy.sh");
    runCommand(shell, [script, String(opts.proxyPort)], toolkitRoot);
    return;
  }

  const script = path.join(toolkitRoot, "install.sh");
  const args = [script, "--target", opts.target];
  if (opts.global) args.push("--global");
  if (opts.headroomProxyUrl) args.push("--headroom-proxy-url", opts.headroomProxyUrl);
  if (opts.verify) args.push("--verify");
  if (opts.yes) args.push("--yes");

  runCommand(shell, args, toolkitRoot);
}

function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) {
    printHelp();
    process.exit(0);
  }
  if (opts.version) {
    console.log(readPackageVersion());
    process.exit(0);
  }

  const toolkitRoot = resolveToolkitRoot(opts.sync);
  if (process.platform === "win32") {
    runWindows(toolkitRoot, opts);
  } else {
    runPosix(toolkitRoot, opts);
  }
}

main();
