# zeroFish Web

Next.js App Router frontend for the zeroFish workbench.

## Scripts

```bash
corepack pnpm --dir apps/web dev
corepack pnpm --dir apps/web build
corepack pnpm --dir apps/web test
corepack pnpm --dir apps/web typecheck
corepack pnpm --dir apps/web e2e:install
corepack pnpm --dir apps/web e2e
```

## Boundaries

- Server Components fetch data through `server/dal/*`
- Client Components own interaction-heavy UI only
- Query cache keys must be centralized
- Sensitive objects must not be passed straight to the client
