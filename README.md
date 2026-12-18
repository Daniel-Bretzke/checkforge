# CheckForge

Interactive, zero-dependency HTML checklists with **real disk persistence** and **one-click AI failure reports**. Built as a portable AI agent skill for **Antigravity / Gemini**, **Claude Code**, **Codex**, and **Cursor**.

## Why CheckForge?

- Static Markdown checklists (`- [ ]`) are hard to track across large QA rounds, deploys, or multi-block audits.
- Plain HTML files opened inside sandboxed iframes lose `localStorage` as soon as you close the pane.
- **CheckForge** solves both with a clean, self-contained HTML UI and **3-layer persistence**:
  1. **Disk Auto-Save (Recommended):** Lightweight local server (`serve_checklist.mjs` / `serve_checklist.py`) saves every click, failure note, and custom item atomically to `<name>_state.json` beside the HTML. Any AI agent can read that JSON directly from disk.
  2. **Portable File Save:** One-click **Save JSON**, **Load JSON**, and **Export Updated HTML** (embeds current state directly into `INITIAL_STATE`).
  3. **Transparent Fallback:** Uses `localStorage` when available and displays an explicit persistence status badge (`Salvo em disco`, `Salvo no navegador`, or `Modo temporario`).

## Features

- **4 item states:** `Pending`, `Done`, `Failed` (auto-opens note input), and `N/A`.
- **Collapsible blocks** with per-block progress (`X/Y`) and failure counters.
- **Instant search & filters:** `All`, `Pending`, `Done`, `Failed`, `N/A`.
- **Add items on the fly:** Log newly discovered bugs during a QA round without regenerating the file.
- **Copy Report for AI:** One-click Markdown summary with total progress and all failed items + notes, ready to paste into any AI chat.
- **Zero external dependencies:** Ships with identical **Node.js 18+ (`.mjs`)** and **Python 3 (`.py`)** stdlib scripts.

## Quick Start

```bash
# 1. Generate an interactive HTML checklist from Markdown or JSON
node scripts/generate_checklist.mjs --input examples/sample.md --output checklist.html

# 2. Serve locally with automatic disk persistence (checklist_state.json)
node scripts/serve_checklist.mjs checklist.html
```

Prefer Python 3? Use the identical Python scripts:

```bash
python3 scripts/generate_checklist.py --input examples/sample.md --output checklist.html
python3 scripts/serve_checklist.py checklist.html
```

## Installing as an AI Agent Skill

Clone this repository into your agent's global skills folder:

- **Antigravity / Gemini:** `~/.gemini/config/skills/checkforge/`
- **Claude Code:** `~/.claude/skills/checkforge/`
- **Cursor / Codex:** `~/.agents/skills/checkforge/` (or project `.agents/skills/checkforge/`)

## Repository Structure

```text
checkforge/
├── SKILL.md                        # Portable agent skill instructions
├── templates/
│   └── checklist_template.html     # Self-contained UI with 3-layer persistence
├── scripts/
│   ├── generate_checklist.mjs      # Node.js generator (zero deps)
│   ├── serve_checklist.mjs         # Node.js local auto-save server (zero deps)
│   ├── generate_checklist.py       # Python 3 generator (zero deps)
│   └── serve_checklist.py          # Python 3 local auto-save server (zero deps)
└── examples/
    └── sample.md                   # Example Markdown input
```

## License

MIT
