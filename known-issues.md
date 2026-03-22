# Known issues

## Local toolchain blockers

### `just` missing in the current harness

- Impact: canonical commands such as `just bootstrap` and `just staging-smoke` cannot be executed directly.
- Workaround: use the documented fallback commands from `README.md` and `infra/README.md`.

### `corepack` missing in the current harness

- Impact: canonical pnpm-based web and contract commands cannot be executed exactly as written.
- Workaround: run the equivalent Node package manager command only in environments where `corepack` is available, and keep `corepack pnpm ...` as the documented source of truth.

### Host Python version is 3.11.6

- Impact: both `services/api` and `services/workflow-worker` declare Python 3.12+, so local bootstrap and test execution are outside the package contract in this harness.
- Workaround: rerun bootstrap and Python-side acceptance on Python 3.12 or newer.

### Host Node version is 18.20.8

- Impact: local web build is blocked because the tracked Next.js version requires Node 20 or newer.
- Workaround: run the web build and staging-style web service with Node 20+.

## Verification blockers

### TypeScript language server is not installed in the harness

- Impact: LSP diagnostics for changed TypeScript files cannot be collected locally.
- Workaround: rely on `corepack pnpm --dir apps/web typecheck` in a Node 20 plus Corepack environment.

### Playwright browser runner is not installed in the current harness

- Impact: `apps/web/package.json` now declares `@playwright/test`, but the current harness has not installed and provisioned the browser runner yet.
- Workaround: run the app dependency install (`corepack pnpm install --frozen-lockfile`) and then the explicit browser entrypoint (`corepack pnpm web:e2e:install`) in a Node 20+ environment before treating browser runs as a hard local gate.

## Staging reference caveats

### `infra/docker/docker-compose.staging.yml` is a reference baseline, not a production deployment recipe

- Impact: the file is useful for local rehearsal and stack wiring review, but it still mounts the repo and installs dependencies at container start because the repo does not ship service Dockerfiles yet.
- Workaround: use it for staging-style validation only, then replace it with image-based deployment assets in the next release lane.
