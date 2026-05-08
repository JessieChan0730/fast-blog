# Repository Guidelines

## Project Structure & Module Organization
`src/` contains the application code. Page-level views live in `src/pages/`, reusable UI in `src/components/`, state in `src/stores/`, API clients in `src/services/`, and shared logic in `src/composables/` and `src/utils/`. Types are centralized in `src/types/`, routing in `src/router/`, and i18n resources in `src/locales/`. Global styles and static assets live under `src/assets/`; public files such as `favicon.svg` are in `public/`.

## Build, Test, and Development Commands
Use `pnpm` for local work.

- `pnpm dev`: start the Vite dev server with the `/api` proxy.
- `pnpm build`: run `vue-tsc` and create a production bundle.
- `pnpm preview`: serve the built app locally.
- `pnpm type-check`: run strict TypeScript checks without building.
- `pnpm lint`: run ESLint with autofix on the repo.
- `pnpm format`: apply Prettier to `src/**/*.{ts,tsx,vue,css,json,md}`.
- `pnpm test`: start Vitest in watch mode.
- `pnpm test:run` / `pnpm test:coverage`: run tests once, optionally with coverage output.

## Coding Style & Naming Conventions
This project uses TypeScript, Vue 3 SFCs, ESLint, and Prettier. Follow 2-space indentation, no semicolons, single quotes, trailing commas, and a 100-character print width. Keep path imports on the `@/` alias when importing from `src/`.

Use `PascalCase` for Vue components (`BlogCard.vue`), `camelCase` for composables and utilities (`useSearch.ts`, `markdown.ts`), and `*.store.ts` / `*.service.ts` suffixes for Pinia stores and API modules. Prefix intentionally unused variables with `_` to satisfy lint rules.

## Testing Guidelines
Vitest runs with `happy-dom` and shared setup from `src/test/setup.ts`. Place tests next to the code they cover or under `src/test/` when shared setup is clearer. Prefer `*.test.ts` naming. Run `pnpm test:coverage` before merging logic-heavy changes; prioritize coverage for stores, services, and utility modules.

## Commit & Pull Request Guidelines
Recent history follows Conventional Commits such as `feat: init api` and `fix: remove view count`. Continue using `feat:`, `fix:`, `refactor:`, and similar scoped summaries in the imperative mood.

PRs should include a short description, linked issue when applicable, and screenshots or recordings for UI changes. Before opening a PR, run `pnpm lint`, `pnpm type-check`, and `pnpm test:run`.

## Configuration Tips
Environment-specific values live in `.env.development` and `.env.production`. Keep secrets out of the repo, and verify `VITE_API_BASE_URL` and `VITE_PORT` before local testing.
