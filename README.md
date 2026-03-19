# zeroFish

面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎。

当前仓库包含：

- 产品需求与系统方案文档
- `services/api` FastAPI 初版骨架
- `apps/web` Next.js 前端骨架
- `services/workflow-worker` Temporal Worker 骨架
- `packages/contracts` OpenAPI 合同生成包
- `infra/docker` 本地开发依赖编排

## 目录

```text
.
├── apps/
│   └── web/
├── services/
│   ├── api/
│   └── workflow-worker/
├── packages/
│   └── contracts/
├── infra/
│   └── docker/
├── prd.md
├── solution-architecture.md
├── frontend-backend-technical-solution.md
├── implementation-spec.md
└── weekly-implementation-plan.md
```

## 先决条件

- `Python 3.12+`
- `Node.js 20+` with Corepack available
- `Docker`
- `uv` 可选，若未安装可使用 `pip`

## 快速开始

1. 复制环境变量模板：

```bash
cp .env.example .env
```

2. 启动本地依赖：

```bash
docker compose -f infra/docker/docker-compose.yml up -d
```

3. 启动 API：

```bash
cd services/api
python -m pip install -e '.[dev]'
uvicorn app.main:app --reload
```

4. 启用 Corepack 并安装工作区依赖：

```bash
corepack enable
corepack pnpm install --frozen-lockfile
```

5. 生成前端合同：

```bash
corepack pnpm contracts:generate
```

6. 启动 Web：

```bash
corepack pnpm web:dev
```

7. 启动 Worker：

```bash
cd services/workflow-worker
python -m pip install -e .
python -m app.main
```

## 常用命令

如果本机安装了 `just`，可使用：

```bash
just docker-up
just dev-api
just dev-web
just gen-contracts
just test-api
```

Node 工作区命令统一通过 `corepack pnpm ...` 执行，不支持 `npm install` 或其他包管理器。

## 文档入口

- [prd.md](/home/zo0043/github/zeroFish/prd.md)
- [solution-architecture.md](/home/zo0043/github/zeroFish/solution-architecture.md)
- [frontend-backend-technical-solution.md](/home/zo0043/github/zeroFish/frontend-backend-technical-solution.md)
- [implementation-spec.md](/home/zo0043/github/zeroFish/implementation-spec.md)
- [weekly-implementation-plan.md](/home/zo0043/github/zeroFish/weekly-implementation-plan.md)
- [sprint-backlog.md](/home/zo0043/github/zeroFish/sprint-backlog.md)
