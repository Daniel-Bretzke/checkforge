---
name: checkforge
description: >-
  Generate interactive, persistent HTML checklists for QA rounds, deployments,
  audits, and multi-block task tracking with real disk persistence (3-layer save:
  local auto-save server, JSON/HTML export, localStorage fallback) and one-click
  Markdown failure reports for AI handoff. Portable across Antigravity/Gemini,
  Claude Code, Codex, and Cursor.
---

# CheckForge — Persistent Interactive Checklists

Use this skill whenever the user needs an interactive checklist (QA test suites,
release checklists, security audits, migration plans, or large multi-block task
lists) that must **never lose progress** when closed or reopened.

## Why CheckForge

Static Markdown checklists (`- [ ]`) are hard to track at scale, while plain
HTML files opened inside sandboxed iframes lose `localStorage` on close.
CheckForge generates a clean, self-contained HTML checklist with **3-layer
persistence**:

1. **Layer 1 — Disk Auto-Save (Recommended):** `scripts/serve_checklist.py`
   serves the HTML locally on `127.0.0.1` and persists every click, status
   change, note, and custom item atomically to `<name>_state.json` beside the
   HTML. Any AI agent can also read `<name>_state.json` directly from disk.
2. **Layer 2 — Portable File Save:** One-click **Save JSON**, **Load JSON**, and
   **Export Updated HTML** (embeds current state into `INITIAL_STATE` inside the
   downloaded `.html` file).
3. **Layer 3 — Transparent Fallback:** Uses `localStorage` when available and
   displays an explicit persistence badge (`Salvo em disco`, `Salvo no navegador`,
   or `Modo temporario`) so the user always knows whether state is persisted.

## Directory Layout

```text
checkforge/
├── SKILL.md
├── templates/
│   └── checklist_template.html
└── scripts/
    ├── generate_checklist.mjs   # Node.js 18+ (zero deps)
    ├── serve_checklist.mjs      # Node.js 18+ (zero deps)
    ├── generate_checklist.py    # Python 3 stdlib (zero deps)
    └── serve_checklist.py       # Python 3 stdlib (zero deps)
```

Both Node.js (`.mjs`) and Python 3 (`.py`) scripts are included with identical
CLI flags, so CheckForge works on any machine with either runtime.

## Workflow

### Step 1 — Prepare the Checklist Source (`.json` or `.md`)

You can feed `generate_checklist` either a **Markdown** file or a **JSON** file.

**Markdown format (`tasks.md`):**
```markdown
# Release QA Checklist
> Optional subtitle shown under the title

## Block 1 — Authentication & Startup
- [ ] Clean install succeeds without errors
- [x] Login persists after restart

## Block 2 — Core Features
- [ ] Create, edit, and delete items
```

**JSON format (`tasks.json`):**
```json
{
  "id": "my_qa_v1",
  "title": "Release QA Checklist",
  "subtitle": "v1.0.0 | Environment: Staging",
  "blocks": [
    {
      "id": "b1",
      "title": "Block 1 — Authentication & Startup",
      "items": [
        ["b1_1", "Clean install succeeds without errors"],
        ["b1_2", "Login persists after restart"]
      ]
    }
  ]
}
```

### Step 2 — Generate the Interactive HTML

Run `generate_checklist.mjs` (Node.js) or `generate_checklist.py` (Python 3):

```bash
node scripts/generate_checklist.mjs \
  --input tasks.md \
  --output checklist.html \
  --title "Release QA Checklist" \
  --subtitle "v1.0.0"
```

### Step 3 — Run with Real Disk Persistence (Recommended)

Start the lightweight local server so every click is saved immediately to
`checklist_state.json`:

```bash
node scripts/serve_checklist.mjs checklist.html
# or: python3 scripts/serve_checklist.py checklist.html
```

Options:
- `--port 8765` — bind a fixed port (default: auto-select free port).
- `--no-open` — do not automatically open the default browser.
- `--state path/to/state.json` — custom state file path (default:
  `<html_stem>_state.json` next to the HTML).

### Step 4 — Optional: Display Inside Antigravity (`generative_ui`)

If the user wants to view the checklist in Antigravity's side pane, copy/write
the generated `.html` as a standalone artifact (`UserFacing: true`,
`RequestFeedback: false`). Because sandboxed iframes do not persist
`localStorage`, remind the user to either:
- Run `serve_checklist.py` for automatic disk persistence, or
- Click **Salvar JSON** / **Exportar HTML** before closing the pane.

## Reading Saved Progress as an AI Agent

The state file `<name>_state.json` has a clean, stable schema:

```json
{
  "version": 1,
  "updatedAt": "2026-12-18T14:30:00.000Z",
  "status": {
    "b1_1": "done",
    "b1_2": "failed",
    "b2_1": "na"
  },
  "notes": {
    "b1_2": "500 error on /api/login when password has symbols"
  },
  "collapsed": {
    "b1": false
  },
  "customItems": [
    {
      "blockId": "b1",
      "id": "custom_1734532200000",
      "text": "Verify OAuth callback timeout"
    }
  ]
}
```

When the user returns with a saved `_state.json` or pastes the Markdown report
from **Copiar relatorio para IA**, inspect `status` (`done` / `failed` / `na`)
and `notes` to focus immediately on failed or pending items.
