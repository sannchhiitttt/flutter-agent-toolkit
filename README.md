<div align="center">

# 🚀 Flutter Agent Toolkit
### *The Ultimate AI-Agentic Development Environment & MCP Suite for Flutter*

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub Stars](https://img.shields.io/github/stars/sannchhiitttt/flutter-agent-toolkit?style=flat&color=blue)](https://github.com/sannchhiitttt/flutter-agent-toolkit/stargazers)
[![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20macOS%20%7C%20Windows-blueviolet)](#-quickstart-installation)
[![Flutter](https://img.shields.io/badge/Flutter-02569B?logo=flutter&logoColor=white)](https://flutter.dev)
[![Dart](https://img.shields.io/badge/Dart-0175C2?logo=dart&logoColor=white)](https://dart.dev)
[![MCP](https://img.shields.io/badge/Protocol-MCP-10B981)](https://modelcontextprotocol.io)

**Supercharge Antigravity, Cursor, Claude Code, and VS Code into an elite Flutter pair-programmer.**

[Features](#-why-this-stack-supercharges-flutter) • [Architecture](#-architecture) • [Quickstart](#-quickstart-installation) • [MCP Servers](#-included-mcp-servers) • [Agent Skills](#-specialized-agent-skills) • [Verification](#-verification--cross-check) • [Author & Credits](#-author--credits)

---

</div>

## 🌟 Why This Stack Supercharges Flutter

Traditional coding agents often suffer from **context amnesia**, **token bloat from verbose logs**, **blind refactoring**, and **an inability to verify UI changes**. The **Flutter Agent Toolkit** solves this by connecting cognitive memory, context compression, structural code intelligence, and live app automation:

| Component | Flutter Superpower | The Pain It Solves |
| :--- | :--- | :--- |
| 🧠 **EvolveMem-Memory** | Retains your state management (Bloc/Riverpod/Signals), theme tokens, API models, and architectural decisions across sessions. | Stops the AI from forgetting project rules and asking repetitive setup questions every conversation. |
| 🗜️ **Headroom MCP & Proxy** | Compresses verbose `flutter test` / `dart analyze` logs, Marionette widget trees, and Graphify JSON payloads before they reach the LLM. | Prevents context window overflow, cuts token usage significantly, and keeps long Flutter debugging sessions sharp. |
| 🕸️ **Graphify AST** | Maps widget hierarchy dependencies, caller trees, and blast radius before touching any file. | Prevents silent regressions and broken provider chains when refactoring complex Flutter widgets. |
| 🎭 **Marionette MCP** | Connects directly to the Dart VM Service to tap buttons, scroll, enter text, and inspect live widget trees. | Enables the AI to visually and functionally test its own Flutter UI code without manual intervention. |
| 🎯 **Dart SDK MCP** | Real-time compiler diagnostics, analyzer errors, hot-reload/restart triggers, and pub package resolution. | Instant feedback on type mismatches, missing imports, and broken constraints. |
| 🎨 **Flutter & UI/UX Skills** | Enforces Flutter architecture, responsive layouts, widget/unit testing, and modern Material 3 / Cupertino design guidance. | Upgrades generic code into high-polish, production-grade mobile, web, and desktop experiences. |

---

## 🏛️ Architecture

```
                    ┌───────────────────────────────────────────────┐
                    │      AI Agent (Antigravity / Cursor / Claude)  │
                    └───────────────────────┬───────────────────────┘
                                            │
                            (Optional Headroom HTTP Proxy / Wrap)
                                            │
                ┌───────────────────────────┼───────────────────────────┐
                ▼                           ▼                           ▼
   ┌─────────────────────────┐ ┌─────────────────────────┐ ┌─────────────────────────┐
   │  🧠 Cognitive & Context │ │   ⚡ Execution Layer    │ │   🎨 Domain Guidance    │
   ├─────────────────────────┤ ├─────────────────────────┤ ├─────────────────────────┤
   │ • EvolveMem Memory      │ │ • Dart SDK MCP          │ │ • Flutter & Dart Skills │
   │   (SQLite + FTS5)       │ │ • Marionette UI Driver  │ │ • UI/UX Design Skills   │
   │ • Headroom Compression  │ │ • Hot Reload / Restart  │ │   (skills-lock.json)    │
   │ • Graphify AST Graph    │ │                         │ │                         │
   └─────────────────────────┘ └─────────────────────────┘ └─────────────────────────┘
```

---

## ⚡ Quickstart Installation

Install and configure everything in one command across **Linux**, **macOS**, and **Windows** — no `git clone`, `chmod +x`, or `Set-ExecutionPolicy` required. Both the `npx` CLI and the OS scripts automatically resolve exact binary paths, generate an **Antigravity IDE plugin bundle** (`.agents/plugins/flutter-agent-toolkit/` or `~/.gemini/config/plugins/flutter-agent-toolkit/` with `--global`), auto-detect installed tools (**VS Code**, **Claude Code**, **Cursor**, **Windsurf**, **Claude Desktop**), safely merge configs without UTF-8 BOM, and run a post-install cross-check suite.

### 🚀 Single-Command `npx` CLI (Recommended)

Run directly in any Flutter project directory (published on npm as [`flutter-agent-toolkit`](https://www.npmjs.com/package/flutter-agent-toolkit)):

```bash
npx flutter-agent-toolkit@latest --target /path/to/your/flutter_project
```

Or install globally:

```bash
npm install -g flutter-agent-toolkit
flutter-agent-toolkit --target /path/to/your/flutter_project
```

*(To run directly from GitHub on npm v12+: `npx --allow-git=all github:sannchhiitttt/flutter-agent-toolkit --target .`)*

> **CLI Options:**
> * `--target <dir>`: Target Flutter workspace (defaults to current directory).
> * `--global`: Installs skills globally into user agent skill directories.
> * `--headroom-proxy-url <url>`: Links `headroom mcp serve` to a local proxy (e.g. `http://127.0.0.1:8787`).
> * `--verify`: Cross-checks prerequisites, MCP paths, JSON, and server handshakes.
> * `--proxy [port]`: Starts the local Headroom compression proxy (default port `8787`).
> * `--uninstall`: Uninstalls toolkit MCP servers and wrappers.
> * *(Note: When run via `npx`, runtime files are persisted to `~/.flutter-agent-toolkit` so MCP paths remain valid after `npx` cache cleanup.)*

---

### 🐧 Manual Install — Linux & 🍎 macOS

```bash
git clone https://github.com/sannchhiitttt/flutter-agent-toolkit.git
cd flutter-agent-toolkit
chmod +x install.sh
./install.sh --target /path/to/your/flutter_project
```

> **Options:**
> * `--target <dir>`: Sets up MCP configuration (with resolved binary paths) and deploys skills into your Flutter workspace.
> * `--global`: Installs skills globally into your user agent skill directories.
> * `--headroom-proxy-url <url>`: Optionally links `headroom mcp serve` to a local proxy (e.g., `http://127.0.0.1:8787`).
> * `--verify`: Runs the prerequisite, path, JSON, and MCP handshake cross-check without reinstalling.

---

### 🪟 Windows (PowerShell)

```powershell
git clone https://github.com/sannchhiitttt/flutter-agent-toolkit.git
cd flutter-agent-toolkit
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\install.ps1 -Target "C:\path\to\your\flutter_project"
```

> **Options:**
> * `-Target <dir>`: Sets up `.vscode\mcp.json` and `.mcp.json` (UTF-8 without BOM) and deploys skills into your workspace.
> * `-Global`: Installs skills globally.
> * `-HeadroomProxyUrl <url>`: Optionally passes `--proxy-url` to `headroom mcp serve`.
> * `-Verify`: Runs the cross-check suite only.

---

## 📦 Included MCP Servers

### 1. 🧠 EvolveMem-Memory
* **What it does**: A lightweight FastMCP server powered by SQLite with full-text search (FTS5).
* **Location**: [`tools/evolvemem_mcp/`](tools/evolvemem_mcp/)
* **Tools**:
  * `remember`: Store key decisions, conventions, and state architectures.
  * `search_memory`: Retrieve past decisions using semantic keywords or tags.
  * `recent_memory`: Snapshot of the latest project memory items.
  * `get_memory`, `forget_memory`, `list_projects`, and `memory_stats`.

### 2. 🗜️ Headroom (`headroomlabs-ai/headroom`)
* **What it does**: Local context-optimization and token-compression engine (`headroom-ai[all]`) installed as both an **MCP server** (`headroom mcp serve`) and an optional **HTTP proxy / CLI wrapper** (`headroom proxy`, `headroom wrap`).
* **Location**: [`tools/headroom/`](tools/headroom/)
* **MCP Tools**:
  * `headroom_compress`: Compress large logs, files, or JSON payloads on demand into compact summaries with a retrieval hash.
  * `headroom_retrieve`: Fetch the exact uncompressed content by hash when full fidelity is needed.
  * `headroom_stats`: Track session token savings and compression metrics.
* **Optional Proxy / Wrap Mode**:
  * Start the local proxy with `./tools/headroom/start-proxy.sh` (Linux/macOS) or `.\tools\headroom\start-proxy.ps1` (Windows), or wrap agents directly via `headroom wrap claude`.

### 3. 🎭 Marionette MCP
* **What it does**: Live Flutter app automation tool for agent pair-programming.
* **Capabilities**:
  * Live widget tree exploration (`get_interactive_elements`).
  * User interaction emulation (`tap`, `double_tap`, `swipe`, `scroll_to`, `enter_text`).
  * Visual inspection (`take_screenshots`) and developer controls (`hot_reload`, `hot_restart`).

### 4. 🕸️ Graphify MCP
* **What it does**: AST knowledge graph generation and dependency impact analyzer.
* **Capabilities**:
  * Explores caller-callee graphs (`query_graph`, `get_node`, `get_neighbors`).
  * Identifies architectural bottlenecks (`god_nodes`) and computes blast radius (`get_pr_impact`).

### 5. 🎯 Dart SDK MCP
* **What it does**: Directly invokes the official Dart compiler MCP server built into the Dart/Flutter SDK (`dart mcp-server`).
* **Capabilities**:
  * Instant static analysis and compile error diagnostics.
  * Pub package search and dependency conflict resolution.
  * LSP symbol inspection across project files.

---

## 🎨 Specialized Agent Skills

The toolkit installs curated agent skills declared in [`skills-lock.json`](skills-lock.json) via `npx skills add` (requires Node.js/`npx`):

* **📱 Flutter Engineering** (`flutter/agent-plugins`):
  * `flutter-apply-architecture-best-practices`
  * `flutter-build-responsive-layout`
  * `flutter-add-widget-test` & `flutter-add-integration-test`
  * `flutter-fix-layout-issues`
  * `flutter-setup-declarative-routing`
* **🎯 Dart Excellence** (`flutter/agent-plugins`):
  * `dart-run-static-analysis`
  * `dart-fix-runtime-errors`
  * `dart-add-unit-test`
* **🎨 UI/UX & Design**:
  * `ui-ux-pro-max` (`nextlevelbuilder/ui-ux-pro-max-skill`)
  * `frontend-design` (`anthropics/skills`)
  * `web-design-guidelines` (`vercel-labs/agent-skills`)
  * `design-taste-frontend` (`Leonxlnx/taste-skill`)

---

## ✅ Verification & Cross-Check

Both installers automatically run [`tools/verify_toolkit.py`](tools/verify_toolkit.py) at the end of setup. You can also run it directly at any time to verify prerequisites, resolved binary paths, BOM-free JSON configs, and live MCP server handshakes:

```bash
python3 tools/verify_toolkit.py --target /path/to/your/flutter_project --toolkit .
```

Or via the installer flags:

```bash
./install.sh --verify --target /path/to/your/flutter_project
```

```powershell
.\install.ps1 -Verify -Target "C:\path\to\your\flutter_project"
```

---

## 🧹 Uninstalling

* **Linux / macOS**: `./uninstall.sh`
* **Windows (PowerShell)**: `.\uninstall.ps1`

---

## 📁 Repository Structure

```
flutter-agent-toolkit/
├── package.json                # Zero-dependency npx CLI package manifest
├── bin/
│   └── cli.js                  # Cross-platform npx orchestrator (Windows/macOS/Linux)
├── install.sh                  # Automated installer for Linux & macOS
├── install.ps1                 # Automated installer for Windows PowerShell
├── uninstall.sh                # Uninstaller for Linux & macOS
├── uninstall.ps1               # Uninstaller for Windows PowerShell
├── skills-lock.json            # Curated registry of agent skills
├── LICENSE                     # MIT License
├── templates/                  # Reference MCP configuration templates
│   ├── vscode-mcp.json         # For .vscode/mcp.json
│   ├── mcp.json                # For project root .mcp.json
│   └── claude-desktop-mcp.json # For Claude Desktop integration
└── tools/
    ├── configure_mcp.py        # Cross-platform binary path resolver & safe JSON merger
    ├── install_skills.py       # Skills deployer (local folder or skills-lock.json via npx)
    ├── verify_toolkit.py       # Post-install requirement & MCP handshake cross-checker
    ├── headroom/               # Headroom MCP & local compression proxy helpers
    │   ├── README.md
    │   ├── start-proxy.sh
    │   └── start-proxy.ps1
    └── evolvemem_mcp/          # FastMCP persistent memory server
        ├── README.md
        ├── server.py           # FastMCP tool declarations
        ├── storage.py          # SQLite FTS5 database implementation
        └── requirements.txt    # Python dependencies
```

---

## 👤 Author & Credits

### 👨‍💻 Created & Maintained by:
**Sanchit Bhise**
* GitHub: [@sannchhiitttt](https://github.com/sannchhiitttt)

### 🙏 Acknowledgments & Credits:
Special thanks to the open-source communities driving modern agentic development:
* **The Flutter & Dart Team** ([Google](https://flutter.dev)) for the `dart mcp-server` and the Flutter ecosystem.
* **Anthropic** for pioneering the [Model Context Protocol (MCP)](https://modelcontextprotocol.io).
* **[Headroom Labs](https://github.com/headroomlabs-ai/headroom)** for the open-source Headroom context compression engine and MCP server.
* The creators of **Marionette MCP** for Flutter UI automation.
* The creators of **Graphify** for AST code knowledge graphing.
* The open-source AI community for curated agent skill patterns.

---

## 📄 License

This project is open-source and available under the [MIT License](LICENSE).

<div align="center">
  <sub>Built with ❤️ for Flutter developers building the future of agentic engineering.</sub>
</div>
