#!/usr/bin/env node
/*
 * Check for hardcoded Chinese strings in source files.
 *
 * Modes:
 *   node scripts/check-i18n.mjs                  scan whole src/ tree
 *   node scripts/check-i18n.mjs <file1> <file2>  check only given files (lint-staged)
 *
 * Exempt:
 *   - src/locales/**
 *   - src/types/auto-imports.d.ts, src/types/components.d.ts (auto-generated)
 *   - Files listed in .i18n-allowlist
 *   - Comments: // ..., block comments, HTML comments
 *
 * Exit 1 if any hardcoded Chinese is found in a non-exempt, non-comment span.
 */

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const ROOT = path.resolve(__dirname, '..')

const CHINESE_RE = /\p{Script=Han}/u
const SCAN_EXTS = new Set(['.vue', '.ts', '.tsx', '.js'])
const SCAN_ROOT = 'src'

const HARD_EXEMPT_PREFIXES = ['src/locales/']
const HARD_EXEMPT_FILES = new Set([
  'src/types/auto-imports.d.ts',
  'src/types/components.d.ts',
])

function toPosix(p) {
  return p.replace(/\\/g, '/')
}

function relToRoot(p) {
  const abs = path.isAbsolute(p) ? p : path.resolve(ROOT, p)
  return toPosix(path.relative(ROOT, abs))
}

function loadAllowlist() {
  const file = path.join(ROOT, '.i18n-allowlist')
  if (!fs.existsSync(file)) return new Set()
  return new Set(
    fs
      .readFileSync(file, 'utf8')
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter((l) => l && !l.startsWith('#'))
      .map(toPosix),
  )
}

function isExempt(rel, allowlist) {
  if (HARD_EXEMPT_FILES.has(rel)) return true
  if (HARD_EXEMPT_PREFIXES.some((p) => rel.startsWith(p))) return true
  if (allowlist.has(rel)) return true
  return false
}

/*
 * Replace comment characters with spaces, preserving line numbers and total length.
 * Order matters: HTML -> block -> line, so /* inside <!-- --> is not re-stripped, etc.
 * Trade-off: a // inside a JS string literal is treated as a comment start. Acceptable
 * here because (a) URLs with CJK are vanishingly rare in this codebase, (b) the worst
 * case is a false negative (a real violation slips through), never a false positive.
 */
function stripComments(src) {
  const mask = (m) => m.replace(/[^\r\n]/g, ' ')
  return src
    .replace(/<!--[\s\S]*?-->/g, mask)
    .replace(/\/\*[\s\S]*?\*\//g, mask)
    .replace(/\/\/[^\r\n]*/g, mask)
}

function checkFile(absPath) {
  const src = fs.readFileSync(absPath, 'utf8')
  const stripped = stripComments(src)
  const strippedLines = stripped.split(/\r?\n/)
  const origLines = src.split(/\r?\n/)
  const hits = []
  for (let i = 0; i < strippedLines.length; i++) {
    if (CHINESE_RE.test(strippedLines[i])) {
      hits.push({ line: i + 1, content: origLines[i].trim() })
    }
  }
  return hits
}

function* walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) {
      yield* walk(full)
    } else if (entry.isFile() && SCAN_EXTS.has(path.extname(entry.name))) {
      yield full
    }
  }
}

function collectTargets(args) {
  if (args.length > 0) return args
  const scanDir = path.join(ROOT, SCAN_ROOT)
  if (!fs.existsSync(scanDir)) return []
  return [...walk(scanDir)]
}

function main() {
  const allowlist = loadAllowlist()
  const targets = collectTargets(process.argv.slice(2))

  let violations = 0
  let scanned = 0
  for (const t of targets) {
    const abs = path.isAbsolute(t) ? t : path.resolve(ROOT, t)
    const rel = relToRoot(abs)
    if (!SCAN_EXTS.has(path.extname(abs))) continue
    if (!fs.existsSync(abs)) continue
    if (isExempt(rel, allowlist)) continue
    scanned++
    for (const h of checkFile(abs)) {
      console.error(`${rel}:${h.line}: ${h.content}`)
      violations++
    }
  }

  if (violations > 0) {
    console.error('')
    console.error(`Found ${violations} hardcoded Chinese string(s) in ${scanned} scanned file(s).`)
    console.error('  Move them to src/locales/{zh-CN,en-US}.ts and use t(\'key\') instead.')
    console.error('  To temporarily exempt a file, add its path to .i18n-allowlist (use sparingly).')
    process.exit(1)
  }
}

main()
