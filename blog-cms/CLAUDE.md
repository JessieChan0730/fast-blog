# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Origin

`blog-cms` is a clone of [vbenjs/vue-vben-admin](https://github.com/vbenjs/vue-vben-admin) (upstream v5.7.0), serving as the CMS frontend that pairs with the FastAPI backend (`blog-api`) of the `fastapi-blog` project. The upstream pnpm + Turborepo monorepo scaffold is intentionally preserved — unfamiliar tooling, conventions, and directory layout almost always come from upstream. Refer to the upstream docs at https://doc.vben.pro/ for framework behavior.

## Toolchain Requirements

- Node `^20.19.0 || ^22.18.0 || ^24.0.0`, pnpm `>=10.0.0` (declared in `package.json#engines`).
- pnpm is enforced via `preinstall: npx only-allow pnpm` — do not use npm or yarn.
- Dependency versions are managed through pnpm **catalog** (`"version": "catalog:"`). Bump versions in the catalog, not in individual `package.json` files.

## Common Commands

Run from the repo root unless noted.

| Task | Command |
| --- | --- |
| Install | `pnpm install` (alias: `pnpm bootstrap`) |
| Dev (interactive picker) | `pnpm dev` |
| Dev a specific app | `pnpm dev:tdesign` / `pnpm dev:docs` |
| Build all | `pnpm build` (Turbo, with `NODE_OPTIONS=--max-old-space-size=8192`) |
| Build a specific app | `pnpm build:tdesign` / `pnpm build:docs` |
| Lint | `pnpm lint` (runs `vsh lint` → oxlint + stylelint) |
| Format | `pnpm format` (runs `vsh lint --format` → oxfmt) |
| Full checks | `pnpm check` → `check:circular` + `check:dep` + `check:type` + `check:cspell` |
| Unit tests | `pnpm test:unit` (Vitest with `--dom` / happy-dom) |
| E2E tests | `pnpm test:e2e` (Playwright via Turbo) |
| Run one Vitest file | `pnpm vitest run --dom path/to/file.test.ts` (or `pnpm -F <pkg> exec vitest run path/to/file.test.ts`) |
| Typecheck one package | `pnpm -F <pkg-name> run typecheck` (e.g. `pnpm -F @fastapi-blog/cms-web run typecheck`) |
| Conventional Commit helper | `pnpm commit` (czg) |
| Clean | `pnpm clean` (node `./scripts/clean.mjs`) |
| Reinstall | `pnpm reinstall` |

`pnpm -F <pkg> <script>` is the standard pattern to scope a command to one workspace package; the CMS app package is `@fastapi-blog/cms-web`.

## Architecture

### Monorepo layout

- **`apps/`** — runnable application entry points:
  - `web-tdesign` — the CMS UI built on TDesign Vue Next. (The upstream repo ships four other UI-library variants — `web-antd`, `web-antdv-next`, `web-ele`, `web-naive` — and a `backend-mock` Nitro server; all were removed when this fork was slimmed down because `blog-cms` only needs one UI and uses the real FastAPI `blog-api` backend.)
  - The app is a thin shell (`src/{adapter,api,layouts,locales,router,store,views}`) that composes shared packages.
  - App path alias: `#/*` → `./src/*` (declared in `package.json#imports`).
- **`packages/`** — shared runtime code consumed by apps via `workspace:*`:
  - `@core/` — framework-agnostic SDK and UI kit, split into `base/{design,icons,shared,typings}`, `composables`, `preferences`, and `ui-kit/{form-ui,layout-ui,menu-ui,popup-ui,shadcn-ui,tabs-ui}`. **No business logic belongs here** (per `packages/@core/README.md`); it is a candidate for future extraction to npm.
  - `effects/` — opinionated runtime building blocks: `access` (permissions), `common-ui`, `hooks`, `layouts`, `plugins`, `request` (HTTP client).
  - `constants`, `icons`, `locales` (i18n with `zh-CN` + `en-US` namespace JSON under `src/langs/`), `preferences`, `stores` (Pinia), `styles`, `types`, `utils`.
- **`internal/`** — build/lint tooling that is not shipped: `lint-configs/{commitlint,eslint,oxfmt,oxlint,stylelint}-config`, `node-utils`, `tailwind-config`, `tsconfig` (shared `base/library/node/web/web-app.json`), `vite-config`.
- **`scripts/`** — repo tooling. Notable: `scripts/vsh` (the `vsh` CLI used by `lint`/`format`/`publint`/`check-*`) and `scripts/turbo-run` (the `turbo-run` used by `pnpm dev`/`pnpm preview`).
- **`docs/`** — VitePress documentation site (the upstream Vben docs, git-ignored — kept locally as an offline reference, not part of the build).

### Dependency direction

`apps/* → packages/effects/* → packages/@core/* → packages/{utils,types,constants,...}`. The UI vendor (`tdesign-vue-next`) is pulled in only at the `apps/web-tdesign` layer so the shared layers stay vendor-neutral.

### Build / task orchestration

Turborepo drives `dev`, `build`, `typecheck`, `test:e2e`, `build:analyze` across the workspace. Two custom dispatchers wrap it:
- `pnpm dev` → `turbo-run dev` (interactive app picker, defined in `scripts/turbo-run`).
- `pnpm preview` → `turbo-run preview`.

`postinstall` runs `pnpm -r run stub --if-present` so workspace packages expose their source through tsdown stubs without a separate build step during development.

### Lint / format / type stack

oxlint + oxfmt (Rust-based, fast) for JS/TS, stylelint for CSS, cspell for spelling, `vue-tsc` for type checking, commitlint + lefthook for git hooks. All of these are wrapped by `vsh` (`internal/lint-configs/*` plus `scripts/vsh`). Run `pnpm format` before large submissions.

### Tests

- **Unit:** Vitest with `--dom` (happy-dom). Place tests beside code as `*.test.ts` or under `__tests__/`, e.g. `packages/utils/src/helpers/__tests__/generate-menus.test.ts`.
- **E2E:** No E2E suite exists right now (the upstream `playground/__tests__/e2e/` was removed with the playground app). The `pnpm test:e2e` script and Turbo `test:e2e` task are still wired; add Playwright tests under `apps/web-tdesign/__tests__/e2e/` if needed.

## Conventions

- **TypeScript + Vue 3** throughout. Components are `kebab-case.vue` (e.g. `user-dropdown.vue`). Source under `src/`. Prefer named exports from package entry files (`src/index.ts`).
- **Commits:** Conventional Commits (`feat(scope): ...`, `fix: ...`, `chore(ci): ...`, etc. — see `README.md` for the full list). Use `pnpm commit` for the guided flow.
- **Browser targets:** modern evergreen browsers only (Chrome 80+ recommended); no IE support.
- **`docs/*`** is git-ignored at the repo root (see `.gitignore`). Be aware before adding files there.
