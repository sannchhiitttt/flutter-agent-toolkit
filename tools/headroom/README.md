# Headroom Context Optimization Integration

[Headroom](https://github.com/headroomlabs-ai/headroom) (`headroom-ai`) compresses bulky Flutter/Dart tool outputs, logs, Marionette widget trees, and Graphify JSON payloads before they fill up your LLM context window.

## Two Ways to Use Headroom

### 1. MCP Server Mode (Enabled Automatically)

The toolkit registers `headroom` in `.mcp.json` and `.vscode/mcp.json` using:

```json
{
  "command": "headroom",
  "args": ["mcp", "serve"]
}
```

This gives your AI agent three on-demand tools:
- `headroom_compress` — compress large logs, files, or JSON payloads into compact summaries with a retrieval hash
- `headroom_retrieve` — fetch the full uncompressed original content by hash when exact detail is required
- `headroom_stats` — inspect token savings and compression metrics

If you also run the local Headroom HTTP proxy, you can link the MCP server to it with `--proxy-url http://127.0.0.1:8787`.

### 2. Local Proxy & CLI Wrapper Mode (Optional)

For transparent automatic compression across every request without changing code:

**Linux / macOS:**
```bash
./tools/headroom/start-proxy.sh
```

**Windows (PowerShell):**
```powershell
.\tools\headroom\start-proxy.ps1
```

Or wrap supported coding agents directly:
```bash
headroom wrap claude
```
