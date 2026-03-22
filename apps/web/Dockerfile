FROM node:20-bookworm

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1

ARG NEXT_PUBLIC_API_BASE_URL=http://api:8000
ENV NEXT_PUBLIC_API_BASE_URL=${NEXT_PUBLIC_API_BASE_URL}

WORKDIR /workspace

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/package.json
COPY packages/contracts/package.json packages/contracts/package.json

RUN corepack enable && corepack pnpm install --frozen-lockfile

COPY . .

RUN corepack pnpm --dir apps/web build

EXPOSE 3000

CMD ["/bin/sh", "-lc", "corepack pnpm --dir apps/web start --hostname 0.0.0.0 --port 3000"]
