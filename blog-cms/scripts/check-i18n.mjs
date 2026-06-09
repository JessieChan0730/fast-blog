#!/usr/bin/env node
/*
 * Check for hardcoded CJK text in blog-cms web-tdesign source files.
 *
 * Modes:
 *   node scripts/check-i18n.mjs                  scan apps/web-tdesign/src
 *   node scripts/check-i18n.mjs <file1> <file2>  check only given files
 *
 * Exempt:
 *   - apps/web-tdesign/src/locales/**
 *   - Files listed in .i18n-allowlist
 *   - Comments: // ..., block comments, HTML comments
 *
 * Exit 1 if any hardcoded CJK text is found in a non-exempt, non-comment span.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');

const CJK_RE = /[\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF]/u;
const SCAN_EXTS = new Set(['.vue', '.ts', '.tsx', '.js']);
const SCAN_ROOT = 'apps/web-tdesign/src';

const HARD_EXEMPT_PREFIXES = ['apps/web-tdesign/src/locales/'];

function toPosix(p) {
  return p.replace(/\\/g, '/');
}

function relToRoot(p) {
  const abs = path.isAbsolute(p) ? p : path.resolve(ROOT, p);
  return toPosix(path.relative(ROOT, abs));
}

function loadAllowlist() {
  const file = path.join(ROOT, '.i18n-allowlist');
  if (!fs.existsSync(file)) return new Set();
  return new Set(
    fs
      .readFileSync(file, 'utf8')
      .split(/\r?\n/)
      .map((line) => line.trim())
      .filter((line) => line && !line.startsWith('#'))
      .map(toPosix),
  );
}

function isExempt(rel, allowlist) {
  if (HARD_EXEMPT_PREFIXES.some((prefix) => rel.startsWith(prefix))) return true;
  if (allowlist.has(rel)) return true;
  return false;
}

/*
 * Replace comment characters with spaces, preserving line numbers and length.
 * This intentionally favors simple, deterministic scanning over a full parser.
 */
function stripComments(src) {
  const mask = (match) => match.replace(/[^\r\n]/g, ' ');
  return src
    .replace(/<!--[\s\S]*?-->/g, mask)
    .replace(/\/\*[\s\S]*?\*\//g, mask)
    .replace(/\/\/[^\r\n]*/g, mask);
}

function checkFile(absPath) {
  const src = fs.readFileSync(absPath, 'utf8');
  const stripped = stripComments(src);
  const strippedLines = stripped.split(/\r?\n/);
  const origLines = src.split(/\r?\n/);
  const hits = [];

  for (let i = 0; i < strippedLines.length; i++) {
    if (CJK_RE.test(strippedLines[i])) {
      hits.push({ line: i + 1, content: origLines[i].trim() });
    }
  }

  return hits;
}

function* walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      yield* walk(full);
    } else if (entry.isFile() && SCAN_EXTS.has(path.extname(entry.name))) {
      yield full;
    }
  }
}

function normalizeArg(arg) {
  const rel = toPosix(arg);
  if (rel.startsWith('blog-cms/')) return rel.slice('blog-cms/'.length);
  return rel;
}

function collectTargets(args) {
  const explicitTargets = args.filter((arg) => arg !== '--');
  if (explicitTargets.length > 0) return explicitTargets.map(normalizeArg);
  const scanDir = path.join(ROOT, SCAN_ROOT);
  if (!fs.existsSync(scanDir)) return [];
  return [...walk(scanDir)];
}

function main() {
  const allowlist = loadAllowlist();
  const targets = collectTargets(process.argv.slice(2));

  let violations = 0;
  let scanned = 0;

  for (const target of targets) {
    const abs = path.isAbsolute(target) ? target : path.resolve(ROOT, target);
    const rel = relToRoot(abs);

    if (!SCAN_EXTS.has(path.extname(abs))) continue;
    if (!fs.existsSync(abs)) continue;
    if (isExempt(rel, allowlist)) continue;

    scanned++;
    for (const hit of checkFile(abs)) {
      console.error(`${rel}:${hit.line}: ${hit.content}`);
      violations++;
    }
  }

  if (violations > 0) {
    console.error('');
    console.error(
      `Found ${violations} hardcoded CJK string(s) in ${scanned} scanned file(s).`,
    );
    console.error(
      'Move user-visible text to locale files and use the project i18n helpers instead.',
    );
    console.error(
      'To temporarily exempt a legacy file, add its path to .i18n-allowlist.',
    );
    process.exit(1);
  }
}

main();
