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
- `just`（Wave 0 规范命令入口；若未安装见下方 fallback）
- `uv` 可选，若未安装可使用 `pip`

## 快速开始

Wave 0 运行时合同（contract）如下：

- 根目录 `.env` 是唯一环境变量入口（`just` 与 API/Worker 配置读取器都会加载）
- 默认种子身份固定为：`reviewer@example.com`（workspace slug `ws_demo`，workspace id `00000000-0000-0000-0000-000000000001`）与 `outsider@example.com`（非该 workspace）
- 操作详情路由保持：`/operations/[operationId]`
- Temporal 在非验收路径仍可选，但异步链路验证名称固定为：`request -> dispatch -> worker -> projection -> UI`

1. 复制环境变量模板：

```bash
cp .env.example .env
```

2. 启动本地依赖：

```bash
just staging-up
```

> fallback（无 `just`）：`docker compose -f infra/docker/docker-compose.yml up -d`

3. 执行标准引导流程（依赖安装、迁移、种子、合同生成）：

```bash
just bootstrap
```

> fallback（无 `just`）：
> `corepack enable && corepack pnpm install --frozen-lockfile`
> `python -m pip install -e 'services/api[dev]'`
> `python -m pip install -e services/workflow-worker`
> `python -m alembic -c services/api/alembic.ini upgrade head`
> `PYTHONPATH=services/api python services/api/scripts/seed_group_templates.py --scope global`
> `PYTHONPATH=services/api python services/api/scripts/seed_demo_event.py`
> `corepack pnpm contracts:generate`

4. 启动 API：

```bash
cd services/api
uvicorn app.main:app --reload
```

5. 启动 Worker：

```bash
cd services/workflow-worker
python -m app.main
```

6. 启动 Web：

```bash
corepack pnpm web:dev
```

7. 运行 Wave 0 标准验证命令：

```bash
just test-api
just test-worker
just test-web
corepack pnpm web:e2e:install
corepack pnpm web:e2e
just staging-smoke
```

## 常用命令

如果本机安装了 `just`，可使用：

```bash
just bootstrap
just test-api
just test-worker
just test-web
corepack pnpm web:e2e:install
corepack pnpm web:e2e
just staging-up
just staging-smoke
```

Node 工作区命令统一通过 `corepack pnpm ...` 执行，不支持 `npm install` 或其他包管理器。

`bootstrap` 现在还会自动种出一个 `P0 Demo Event`，这样 fresh database 下的 dashboard/workbench/demo 路径不会因为没有任何事件而直接卡住。

## 发布与验收工件

- API 烟雾脚本：`bash scripts/load/api-smoke.sh`
- workbench 读路径脚本：`bash scripts/load/workbench-read.sh`
- 演示步骤：`scripts/e2e/demo-flow.md`
- 演示检查单：`scripts/e2e/demo-checklist.md`
- staging 参考编排：`infra/docker/docker-compose.staging.yml`
- 基础设施说明：`infra/README.md`
- P0 验收与收尾：`p0-acceptance-report.md`、`known-issues.md`、`p1-backlog.md`

## 文档入口

- [prd.md](/home/zo0043/github/zeroFish/prd.md)
- [solution-architecture.md](/home/zo0043/github/zeroFish/solution-architecture.md)
- [frontend-backend-technical-solution.md](/home/zo0043/github/zeroFish/frontend-backend-technical-solution.md)
- [implementation-spec.md](/home/zo0043/github/zeroFish/implementation-spec.md)
- [weekly-implementation-plan.md](/home/zo0043/github/zeroFish/weekly-implementation-plan.md)
- [sprint-backlog.md](/home/zo0043/github/zeroFish/sprint-backlog.md)
