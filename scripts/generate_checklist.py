#!/usr/bin/env python3
"""Generate a CheckForge interactive HTML checklist from Markdown or JSON."""

import argparse
import html
import json
import re
from pathlib import Path


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower()).strip("_")
    return slug or "checklist"


def parse_markdown(md_text: str) -> tuple[dict, dict]:
    title = "Checklist Interativo"
    subtitle = ""
    blocks: list[dict] = []
    initial_status: dict[str, str] = {}
    current_block = None

    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# ") and title == "Checklist Interativo":
            title = line[2:].strip()
            continue
        if line.startswith("> ") and not subtitle and not blocks:
            subtitle = line[2:].strip()
            continue
        if line.startswith("## "):
            block_idx = len(blocks) + 1
            current_block = {
                "id": f"b{block_idx}",
                "title": line[3:].strip(),
                "items": [],
            }
            blocks.append(current_block)
            continue

        m = re.match(r"^[-*]\s+\[([ xX~!])\]\s+(.*)$", line)
        if m:
            if current_block is None:
                current_block = {"id": "b1", "title": "Geral", "items": []}
                blocks.append(current_block)
            mark, item_text = m.group(1), m.group(2).strip()
            item_id = f"{current_block['id']}_{len(current_block['items']) + 1}"
            current_block["items"].append([item_id, item_text])
            if mark.lower() == "x":
                initial_status[item_id] = "done"
            elif mark == "!":
                initial_status[item_id] = "failed"
            elif mark == "~":
                initial_status[item_id] = "na"

    config = {
        "id": slugify(title),
        "title": title,
        "subtitle": subtitle,
        "blocks": blocks,
    }
    initial_state = {
        "version": 1,
        "updatedAt": None,
        "status": initial_status,
        "notes": {},
        "collapsed": {},
        "customItems": [],
    }
    return config, initial_state


def load_input(input_path: Path) -> tuple[dict, dict]:
    raw = input_path.read_text(encoding="utf-8")
    if input_path.suffix.lower() == ".json":
        data = json.loads(raw)
        config = {
            "id": data.get("id") or slugify(data.get("title", input_path.stem)),
            "title": data.get("title", "Checklist Interativo"),
            "subtitle": data.get("subtitle", ""),
            "blocks": data.get("blocks", []),
        }
        initial_state = data.get(
            "initialState",
            {
                "version": 1,
                "updatedAt": None,
                "status": {},
                "notes": {},
                "collapsed": {},
                "customItems": [],
            },
        )
        return config, initial_state
    return parse_markdown(raw)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a CheckForge HTML checklist from .md or .json."
    )
    parser.add_argument("--input", "-i", required=True, help="Path to .md or .json file")
    parser.add_argument("--output", "-o", required=True, help="Output .html file path")
    parser.add_argument("--title", help="Override checklist title")
    parser.add_argument("--subtitle", help="Override checklist subtitle")
    parser.add_argument("--id", dest="checklist_id", help="Override checklist ID")
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    output_path = Path(args.output).resolve()
    template_path = Path(__file__).resolve().parent.parent / "templates" / "checklist_template.html"

    config, initial_state = load_input(input_path)
    if args.title:
        config["title"] = args.title
    if args.subtitle is not None:
        config["subtitle"] = args.subtitle
    if args.checklist_id:
        config["id"] = slugify(args.checklist_id)

    template = template_path.read_text(encoding="utf-8")
    rendered = (
        template.replace("__CHECKFORGE_TITLE__", html.escape(config["title"]))
        .replace("__CHECKFORGE_CONFIG__", json.dumps(config, ensure_ascii=False))
        .replace("__CHECKFORGE_INITIAL_STATE__", json.dumps(initial_state, ensure_ascii=False))
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered, encoding="utf-8")
    total_items = sum(len(b.get("items", [])) for b in config.get("blocks", []))
    print(f"Generated {output_path} ({len(config['blocks'])} blocks, {total_items} items)")


if __name__ == "__main__":
    main()
