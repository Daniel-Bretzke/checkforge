#!/usr/bin/env node
/**
 * Generate a CheckForge interactive HTML checklist from Markdown or JSON.
 * Zero external dependencies (Node.js 18+ stdlib).
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

function slugify(text) {
  return String(text || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '') || 'checklist';
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function parseArgs(argv) {
  const args = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--input' || a === '-i') args.input = argv[++i];
    else if (a === '--output' || a === '-o') args.output = argv[++i];
    else if (a === '--title') args.title = argv[++i];
    else if (a === '--subtitle') args.subtitle = argv[++i];
    else if (a === '--id') args.id = argv[++i];
  }
  return args;
}

function parseMarkdown(mdText) {
  let title = 'Checklist Interativo';
  let subtitle = '';
  const blocks = [];
  const initialStatus = {};
  let currentBlock = null;

  for (const rawLine of mdText.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    if (line.startsWith('# ') && title === 'Checklist Interativo') {
      title = line.slice(2).trim();
      continue;
    }
    if (line.startsWith('> ') && !subtitle && blocks.length === 0) {
      subtitle = line.slice(2).trim();
      continue;
    }
    if (line.startsWith('## ')) {
      currentBlock = {
        id: `b${blocks.length + 1}`,
        title: line.slice(3).trim(),
        items: [],
      };
      blocks.push(currentBlock);
      continue;
    }
    const m = line.match(/^[-*]\s+\[([ xX~!])\]\s+(.*)$/);
    if (m) {
      if (!currentBlock) {
        currentBlock = { id: 'b1', title: 'Geral', items: [] };
        blocks.push(currentBlock);
      }
      const mark = m[1];
      const text = m[2].trim();
      const itemId = `${currentBlock.id}_${currentBlock.items.length + 1}`;
      currentBlock.items.push([itemId, text]);
      if (mark.toLowerCase() === 'x') initialStatus[itemId] = 'done';
      else if (mark === '!') initialStatus[itemId] = 'failed';
      else if (mark === '~') initialStatus[itemId] = 'na';
    }
  }

  return {
    config: { id: slugify(title), title, subtitle, blocks },
    initialState: {
      version: 1,
      updatedAt: null,
      status: initialStatus,
      notes: {},
      collapsed: {},
      customItems: [],
    },
  };
}

function loadInput(inputPath) {
  const raw = fs.readFileSync(inputPath, 'utf8');
  if (path.extname(inputPath).toLowerCase() === '.json') {
    const data = JSON.parse(raw);
    return {
      config: {
        id: data.id || slugify(data.title || path.basename(inputPath, '.json')),
        title: data.title || 'Checklist Interativo',
        subtitle: data.subtitle || '',
        blocks: Array.isArray(data.blocks) ? data.blocks : [],
      },
      initialState: data.initialState || {
        version: 1,
        updatedAt: null,
        status: {},
        notes: {},
        collapsed: {},
        customItems: [],
      },
    };
  }
  return parseMarkdown(raw);
}

const args = parseArgs(process.argv.slice(2));
if (!args.input || !args.output) {
  console.error('Usage: node generate_checklist.mjs --input <file.md|file.json> --output <out.html> [--title "..."] [--subtitle "..."] [--id "..."]');
  process.exit(1);
}

const inputPath = path.resolve(args.input);
const outputPath = path.resolve(args.output);
const templatePath = path.resolve(__dirname, '..', 'templates', 'checklist_template.html');

const { config, initialState } = loadInput(inputPath);
if (args.title) config.title = args.title;
if (args.subtitle !== undefined) config.subtitle = args.subtitle;
if (args.id) config.id = slugify(args.id);

const template = fs.readFileSync(templatePath, 'utf8');
const rendered = template
  .replace('__CHECKFORGE_TITLE__', escapeHtml(config.title))
  .replace('__CHECKFORGE_CONFIG__', JSON.stringify(config))
  .replace('__CHECKFORGE_INITIAL_STATE__', JSON.stringify(initialState));

fs.mkdirSync(path.dirname(outputPath), { recursive: true });
fs.writeFileSync(outputPath, rendered, 'utf8');

const totalItems = config.blocks.reduce((sum, b) => sum + (b.items?.length || 0), 0);
console.log(`Generated ${outputPath} (${config.blocks.length} blocks, ${totalItems} items)`);
