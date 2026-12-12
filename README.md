<p align="center">
  <img src="app/web/kairo.svg" alt="Kairo Logo" width="76" height="76">
</p>

<h1 align="center">Kairo</h1>

<p align="center">
  <strong>A portable Windows desktop AI agent for local (llama.cpp + MTP) and cloud models.</strong>
</p>

<p align="center">
  <img alt="Platform" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6?logo=windows&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.129-009688?logo=fastapi&logoColor=white">
  <img alt="llama.cpp" src="https://img.shields.io/badge/llama.cpp-Vulkan%20%2B%20MTP-8A2BE2">
  <img alt="OpenRouter" src="https://img.shields.io/badge/providers-OpenRouter%20%7C%20Ollama%20%7C%20Cloud-6467F2">
  <img alt="Portable" src="https://img.shields.io/badge/install-portable-2ea44f">
  <img alt="Tests" src="https://img.shields.io/badge/tests-875%2B%20pytest-4c1">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-yellow.svg"></a>
</p>

<p align="center">
  <a href="#screenshots">Screenshots</a> ·
  <a href="#features">Features</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#getting-started">Getting Started</a> ·
  <a href="#security">Security</a>
</p>

---

Kairo is a portable desktop AI agent for Windows. It runs local models on your own machine through `llama.cpp` (with Vulkan GPU acceleration and **MTP speculative decoding**) or connects to **OpenRouter**, **Ollama**, **LM Studio**, and OpenAI-compatible cloud providers. It chats, edits code inside a scoped project workspace, runs commands (with optional **Windows AppContainer sandbox**), drives the browser and native Windows apps, and exposes local **Ollama / OpenAI / Anthropic** endpoints for external tools like Claude Code.

The interface follows a clean Claude Desktop layout (dark, light, One Dark, Dracula, and Tokyo Night themes, Turkish & English UI), and its skills, plugins, hooks, sub-agent profiles, and MCP configuration are compatible with Claude Code.

**Product Owner: Umut Çelik** · [X](https://x.com/palamut62) · [GitHub](https://github.com/palamut62)

> Switch interface language anytime under **Settings > Appearance > Dil / Language** (`Turkish` / `English`).

---

## Table of Contents

- [Screenshots](#screenshots)
- [Features](#features)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Requirements](#requirements)
- [Getting Started](#getting-started)
- [Keyboard Shortcuts & System Tray](#keyboard-shortcuts--system-tray)
- [Development](#development)
- [Security](#security)
- [License](#license)
- [Third-Party Notices](#third-party-notices)

---

## Screenshots

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/chat-dark.png" alt="Kairo Chat - Dark Theme" width="100%"><br>
      <sub><b>Main Workspace (Dark Theme)</b> - Chat, session sidebar, right context panel & status bar</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/chat-light.png" alt="Kairo Chat - Light Theme" width="100%"><br>
      <sub><b>Main Workspace (Light Theme)</b> - Warm light theme with accessible contrast</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/models-mtp.png" alt="Models & MTP Speedup" width="100%"><br>
      <sub><b>Models & Store (English UI)</b> - Official Gemma 4 E4B with <code>fast (MTP)</code> speculative decoding</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/settings-ai.png" alt="AI Settings" width="100%"><br>
      <sub><b>AI Settings</b> - Local, OpenRouter, Ollama & cloud provider selector with DPAPI key vault</sub>
    </td>
  </tr>
</table>

---

## Features

### Models, MTP Speedup & Local Gateway
- **Local (`llama.cpp`, Vulkan + MTP):** Built-in support for official **Gemma 4 E4B** (default) with automatic **MTP speculative decoding** (`--spec-type draft-mtp`) when a draft GGUF is present, plus 8K / 16K / 32K context sizes and free-RAM checks.
- **Model Store (Hugging Face & Ollama):** Search GGUF models with hardware fit badges (`Runs` / `Struggles` / `Won't run`), resumable downloads, SHA256 verification, and automatic MTP draft pairing.
- **Cloud & Local Providers:** OpenRouter (live catalog, 24h cache, free-only filter, real-request Test button), Ollama, LM Studio, OpenAI, Anthropic, Gemini, DeepSeek, Groq, Mistral, xAI, Cerebras, Together, and Custom base URL.
- **Privacy & Cost Router:** Mark any project as **Private** or set a **daily cloud budget (`gunluk_butce_usd`)** to automatically route chats and agent runs to a local fallback model. Includes a 7/30-day cost & cache savings analytics panel (`/maliyet`).
- **Local Server Gateway (`127.0.0.1:11434`):** While Kairo is open (or headless via `Sunucu.bat`), it serves Ollama (`/api/*`), OpenAI (`/v1/*`), and Anthropic (`/v1/messages`) endpoints so Claude Code (`Claude-Yerel.bat`) and other apps can use your local models with no API key.

### Chat, Multimodal & Voice
- Streaming responses, **Stop**, collapsible live thinking block, thinking depth (`Off` / `Balanced` / `Deep`), history search, fork, pin, rewind, export, and side chat panel (`Ctrl+;`).
- **Attachments:** Images (OCR / vision Q&A), PDFs (text layer or page-by-page OCR), audio (`wav`/`mp3` via Gemma 4), and text files with drag-and-drop and clipboard paste.
- **Voice Chat Mode & Dictation:** Local Gemma 4 or optional cloud dictation with hands-free voice chat mode (dictate -> auto-send -> read reply aloud).
- **Slash Commands & Workflows:** `/compact`, `/cost`, `/todos`, `/export`, `/rewind`, `/resume`, `/diff`, `/review`, `/security-review`, `/maliyet`, `/akis <template>`, plus custom `.claude/commands` and parameterized workflow templates.

### Agent Engine, Sandbox & Collaboration
- **Scoped Workspaces & Policy Engine:** Single `PolitikaMotoru` gating UI, CLI, SDK, MCP, sub-agents, and interactive UI cards. Modes: `Chat`, `Plan` (read-only), `Ask`, `Auto`, and `Full access` (destructive actions and sensitive files like `.env` / SSH keys are still protected).
- **Windows AppContainer Sandbox (No Docker):** Optional native Windows sandbox isolating agent commands to the project root with networking disabled, plus optional Podman/Docker isolation.
- **Developer Tools:** Atomic file edit/patch with hash check and hunk-level undo checkpoints, background terminal, hardened `git` / `worktree` tools, AST/BM25 symbol search (`proje_sembol_ara`), LSP diagnostics, Jupyter notebooks, and GitHub issue/PR tools.
- **Multi-Session Coordination & Sub-Agents:** Persistent `koordinasyon.json` board for file leases and cross-session messaging, Coordinator/Implementer split models, isolated `git worktree` sub-agent profiles, and **VS Code bridge** (`integrations/vscode/`, `Ctrl+Alt+K`).
- **CLI Permission Bridge:** Drive **Claude Code**, **Codex**, and **Antigravity** CLIs with Kairo's `PreToolUse` approval modal when full access is off.
- **Persistent Agents, Routines & Remote Control:** Scheduled routines, Telegram bot (`/onaylar`, `/onayla`, `/reddet` remote approvals), webhooks, and a mobile-friendly remote web UI.

### Skills, Plugins, MCP & Automation
- **Claude Code Compatible:** Auto-discovers `~/.claude/CLAUDE.md` (`@import`), `~/.claude/skills`, `.claude-plugin` plugins/marketplaces, hooks, and `.mcp.json`.
- **On-Demand MCP Loading:** Deferred tool schemas loaded via `arac_bul` (reduces a 128-tool setup from ~51K to ~17K tokens per turn), with stdio + streamable HTTP + OAuth PKCE.
- **Web, Browser & Desktop Automation:** DuckDuckGo/Exa/Parallel search, isolated Playwright browser control, and Windows UI Automation desktop control (never automates UAC or sign-in dialogs).

---

## Architecture

```mermaid
flowchart LR
    UI["pywebview (WebView2, Frameless)\nVanilla HTML / CSS / ES Modules"] <-->|Fetch + Incremental SSE\nX-YAS-Oturum| API["FastAPI (app/api.py + app/routers/)"]
    VSC["VS Code Extension\n& Remote / Telegram"] <-->|Loopback / Tunnel| API
    API --> SVC["Services Layer\nSohbet | ModelYonetici | Yonlendirici\nModelMagaza | Skiller | Hafiza"]
    API --> AGT["Agent Engine (app/agent/)\nRunner | PolitikaMotoru | Koordinasyon\nWorktree | MCP | Tarayici | Masaustu"]
    AGT -->|Scoped Commands| SBX["Windows AppContainer Sandbox\nor Podman / Docker"]
    SVC --> LLM["YerelLLM (llama-server + MTP)"]
    SVC --> CLD["Cloud & Local Providers\nOpenRouter | Ollama | LM Studio | OpenAI"]
    API --> GW["Local Gateway (:11434)\nOllama / OpenAI / Anthropic API"]
```

---

## Project Structure

```text
kairo/
├── app/
│   ├── main.py              # Entry point (pywebview desktop, --tarayici, --sunucu, --kum-arac-kur)
│   ├── api.py               # FastAPI lifespan, loopback security middleware, service wiring
│   ├── routers/             # 5 domain APIRouters (modeller, sohbet_hafiza, eklentiler, proje_ve_sistem, ajan_ve_otomasyon)
│   ├── agent/               # Runner, PolitikaMotoru, Windows AppContainer (kum.py), MCP, worktree, LSP, browser, desktop
│   ├── services/            # Chat engine, YerelLLM (llama.cpp + MTP), OpenRouter, cloud providers, router, DPAPI vault, gateway
│   ├── skills/              # Built-in skills (security scan, docx, pdf)
│   └── web/                 # Zero-build vanilla ES modules, themes (app.css), i18n (en.json, i18n.js)
├── docs/screenshots/        # Live application screenshots
├── integrations/vscode/     # Zero-dependency VS Code context bridge extension
├── paketleme/               # PyInstaller spec, derle.bat, smoke.ps1, launchers (Baslat.bat, Claude-Yerel.bat)
├── sdk/ts/                  # TypeScript SDK for Kairo API
├── tests/                   # 107 pytest modules (875+ tests with fake llama-server)
└── action.yml               # GitHub Action integration
```

---

## Local data and recovery

Settings → Privacy and backups shows the effective chat model and network policy. The model check looks up local availability or a provider catalog without sending a chat prompt.

Optional automatic backups run on the first desktop launch each day. The seven most recent manual and automatic snapshots share the same retention limit. They contain conversation text in **unencrypted** compressed files under `data/sohbet-yedekleri`. Delete snapshots separately if you want to remove sensitive text. Restore creates new conversations and does not restore attachments, tasks or settings.

Reported costs are indexed in `data/harcamalar.sqlite3`. Deleting or copying a chat leaves reported spending unchanged. This local estimate excludes requests without usage data and cannot recover costs of chats removed before migration.

| Platform | Desktop support |
| --- | --- |
| Windows | Portable build, WebView2 and RAM controls |
| Linux / macOS | Desktop build unverified. Process management unavailable |

## Requirements

- **OS:** Windows 10 / 11 (WebView2 is preinstalled).
- **From source:** Python 3.12+.
- **Cloud only:** An OpenRouter or compatible provider API key (no local model files needed).
- **Local models:** `llama.cpp\llama-server.exe` (Vulkan) and `models\*.gguf` (can be downloaded directly from Kairo's built-in Model Store). Plan for ~1-2 GB of free RAM above the model size on integrated GPUs.
- **Optional:** Git, `gh` CLI, Node.js, Podman/Docker, Claude Code / Codex / Antigravity CLI.

---

## Getting Started

### Portable Build (Recommended)

1. Download or build the portable folder (`Kairo\`).
2. Run `Baslat.bat` or `Kairo.exe`.
3. All settings, chats, and DPAPI-encrypted keys stay in `data\` inside the folder (no registry entries, no AppData pollution, no admin rights required). To uninstall, delete the folder.

The local model folder is discovered in order: `YEREL_LLM_DIZIN` env var -> `<app>\llm` -> `<parent>\llm` -> `%USERPROFILE%\Projects\llm` (configurable under **Settings > Model folder**).

### Run From Source

```powershell
pip install -r requirements.txt
.\baslat.bat                  # Desktop window (pywebview)
python -m app --tarayici      # Open in default web browser
python -m app --sunucu        # Headless local API gateway only
python -m app --version
```

Override the data directory when running from source with `YAS_VERI_DIZINI`.

---

## Keyboard Shortcuts & System Tray

| Shortcut | Action |
| :--- | :--- |
| `Ctrl+L` | Focus chat composer |
| `Ctrl+;` | Toggle side chat panel |
| ``Ctrl+` `` | Toggle integrated terminal dock |
| `Ctrl+Alt+K` (VS Code) | Send active selection/file context to Kairo |
| `!command` / `#note` | Quick shell shortcut / memory note in composer |
| `/` / `@` | Slash command and file/skill autocomplete |

Optional **System Tray** mode keeps Kairo running in the background with a global quick-launch shortcut and optional launch-at-startup.

---

## Development

```powershell
pip install -r requirements-dev.txt
python -m ruff format --check app tests
python -m ruff check app tests
python -m pytest --cov
.\paketleme\derle.bat         # Clean venv PyInstaller build + smoke.ps1 -> dist\Kairo\
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for branch, commit, and testing guidelines.

---

## Security

- **Loopback-only API:** Binds strictly to `127.0.0.1` with `Host` / `Origin` validation and per-session `X-YAS-Oturum` token.
- **Secret Protection:** API keys, Telegram/webhook/MCP tokens, and user secrets are encrypted at rest with Windows **DPAPI** (`data/`) and never sent back to the frontend or printed unmasked in logs.
- **Defense in Depth:** Canonical path validation (`realpath` + `normcase`), hardened `git` config flags, SSRF/loopback guards for custom providers, and optional Windows AppContainer sandboxing.
- **Full Access Mode:** Lets the agent write files, run commands, and drive apps without per-step approval. Enable only on trusted workspaces.

See [SECURITY.md](SECURITY.md) for vulnerability reporting.

---

## License

[MIT](LICENSE) (c) 2026 Umut Çelik. Built-in skills and third-party components are subject to their own licenses.

## Third-Party Notices

See `NOTICE-openbot.md`, `NOTICE-dsh-superagent.md`, and `app/skills/NOTICE.txt` for design inspirations and built-in skills.
