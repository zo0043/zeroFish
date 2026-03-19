# Contracts Package

This package owns generated TypeScript contracts derived from the root OpenAPI definition.

## Source

- `../../openapi-v1-initial.yaml`

## Generate

```bash
corepack pnpm --dir packages/contracts generate
```

Generated output is written to `src/generated.ts`.
