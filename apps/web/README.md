# zeroFish Web

Next.js App Router frontend for the zeroFish workbench.

## Scripts

```bash
pnpm --dir apps/web dev
pnpm --dir apps/web build
pnpm --dir apps/web test
pnpm --dir apps/web typecheck
```

## Boundaries

- Server Components fetch data through `server/dal/*`
- Client Components own interaction-heavy UI only
- Query cache keys must be centralized
- Sensitive objects must not be passed straight to the client

