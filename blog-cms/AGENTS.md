# Repository Guidelines

## Project Structure & Module Organization

This project was pulled from `vue-vben-admin` and keeps the upstream pnpm/Turbo monorepo layout. Application entry points live in `apps/`, including UI variants such as `web-antd`, `web-ele`, `web-naive`, `web-tdesign`, plus `backend-mock`. Shared runtime packages live in `packages/`; notable areas include `@core/` base and UI kit modules, `effects/`, `stores/`, `utils/`, `styles/`, `locales/`, and `icons/`. Internal build and lint tooling is under `internal/`, repository scripts are in `scripts/`, docs are in `docs/`, and the demo/test app is in `playground/`.

## Build, Test, and Development Commands

Use pnpm only; `preinstall` enforces this.

- `pnpm bootstrap` or `pnpm install`: install workspace dependencies.
- `pnpm dev`: start the default Turbo dev workflow.
- `pnpm dev:antd`, `pnpm dev:ele`, `pnpm dev:naive`, `pnpm dev:tdesign`, `pnpm dev:play`: run one app locally.
- `pnpm build`: build all packages/apps with Turbo.
- `pnpm build:antd`, `pnpm build:ele`, `pnpm build:naive`, `pnpm build:tdesign`, `pnpm build:play`: build a specific app.
- `pnpm lint`: run repository lint checks.
- `pnpm format`: apply configured formatting.
- `pnpm check`: run circular dependency, dependency, type, and spell checks.

## Coding Style & Naming Conventions

Use TypeScript and Vue 3 conventions already present in the repo. Keep source files in `src/`, tests beside code in `__tests__/` or as `*.test.ts`, and Vue components as kebab-case filenames such as `user-dropdown.vue`. Prefer named exports from package entry files (`src/index.ts`). Formatting and linting are handled by the workspace `vsh lint`, oxlint/oxfmt, stylelint, and shared internal configs; run `pnpm format` before large submissions.

## Testing Guidelines

Unit tests use Vitest with DOM support: run `pnpm test:unit`. E2E tests use Playwright through Turbo: run `pnpm test:e2e`. Add focused `*.test.ts` files near changed logic, for example `packages/utils/src/helpers/__tests__/generate-menus.test.ts`. For UI or route changes, prefer adding coverage in the relevant app or `playground/__tests__/e2e/`.

## Commit & Pull Request Guidelines

Follow Conventional Commits used in history and README examples, such as `feat(scope): add x`, `fix: resolve login error`, `chore(ci): update checks`, or `docs: clarify setup`. Use `pnpm commit` for the guided commit flow when available. Pull requests should include a concise description, linked issue when relevant, screenshots or recordings for UI changes, and the exact validation commands run.

## Security & Configuration Tips

Use Node `^20.19.0 || ^22.18.0 || ^24.0.0` and pnpm `>=10.0.0` as declared in `package.json`. Do not commit local secrets, generated build output, or environment-specific configuration. Keep dependency changes intentional and verify them with `pnpm check` and the relevant build command.
