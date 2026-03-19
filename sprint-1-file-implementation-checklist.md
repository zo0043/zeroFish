# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> Sprint 1 逐文件实现清单  
> 版本：v1.0  
> 日期：2026-03-18

## 1. 文档目的

把 [sprint-backlog.md](/home/zo0043/github/zeroFish/sprint-backlog.md) 中 `Sprint 1` 的 Story 下钻到文件级，实现“工程师拿到后即可按文件开工”。

本清单只覆盖：

- `S1-1` 单仓结构初始化
- `S1-2` 本地依赖编排
- `S1-3` 前端基础应用初始化
- `S1-4` 合同生成链路
- `S1-5` 基础质量门禁

## 2. Sprint 1 目标

Sprint 1 结束时，仓库必须满足：

1. 具备单仓多应用骨架
2. 具备本地依赖启动能力
3. 具备前端基础应用
4. 具备 OpenAPI 合同生成链路
5. 具备最小测试与 CI 基线

Sprint 1 不做：

- 复杂业务 API 改造
- 数据库大规模扩表
- Temporal 业务 workflow 实现
- workbench 真实交互实现

## 3. 当前基线约束

当前仓库已存在：

- `services/api`
- `openapi-v1-initial.yaml`
- 若干架构和实现文档

当前仓库尚不存在：

- `apps/web`
- `services/workflow-worker`
- `packages/contracts`
- `infra/docker`
- 根级 workspace 管理文件

因此 Sprint 1 以“新增骨架 + 更新 API 工程基线”为主。

## 4. 目录级目标结构

Sprint 1 结束后，目标目录至少应为：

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
├── README.md
├── .env.example
├── .editorconfig
├── .gitignore
├── justfile
├── package.json
└── pnpm-workspace.yaml
```

## 5. 根目录文件清单

### 5.1 `README.md`

- 动作：`新建`
- 对应 Story：`S1-1`
- 负责人泳道：`Platform`
- 目的：
  - 说明项目定位
  - 说明仓库结构
  - 说明本地启动顺序
  - 链接到 PRD、技术方案、周计划和 backlog
- 最少内容：
  - 项目简介
  - 仓库结构
  - 本地依赖启动命令
  - API/Web/Worker 启动命令
  - 文档入口
- 验收：
  - 新成员只看该文件能完成本地启动

### 5.2 `.editorconfig`

- 动作：`新建`
- 对应 Story：`S1-1`
- 负责人泳道：`Platform`
- 目的：
  - 统一缩进、换行、结尾空格和编码
- 最少规则：
  - UTF-8
  - LF
  - 2 空格用于前端配置文件
  - 4 空格用于 Python
  - `insert_final_newline = true`
- 验收：
  - Python、TS、YAML、Markdown 具备统一编辑规则

### 5.3 `.gitignore`

- 动作：`新建或更新`
- 对应 Story：`S1-1`
- 负责人泳道：`Platform`
- 目的：
  - 屏蔽 Python、Node、Next.js、pytest、ruff、Temporal、本地环境产物
- 最少忽略项：
  - `.venv/`
  - `node_modules/`
  - `.next/`
  - `.pytest_cache/`
  - `.ruff_cache/`
  - `.env`
  - `coverage/`
  - `dist/`
- 验收：
  - 常见开发缓存和本地敏感配置不会误入版本库

### 5.4 `.env.example`

- 动作：`新建`
- 对应 Story：`S1-1`, `S1-2`
- 负责人泳道：`Platform`
- 目的：
  - 固定环境变量命名
- 最少变量：
  - `API_HOST`
  - `API_PORT`
  - `API_DATABASE_URL`
  - `API_REDIS_URL`
  - `TEMPORAL_HOST`
  - `TEMPORAL_NAMESPACE`
  - `MINIO_ENDPOINT`
  - `MINIO_ACCESS_KEY`
  - `MINIO_SECRET_KEY`
  - `NEXT_PUBLIC_API_BASE_URL`
- 验收：
  - API、Web、Worker 不再各自发明环境变量命名

### 5.5 `justfile`

- 动作：`新建`
- 对应 Story：`S1-1`, `S1-2`, `S1-5`
- 负责人泳道：`Platform`
- 目的：
  - 提供统一开发入口
- 最少命令：
  - `bootstrap`
  - `docker-up`
  - `docker-down`
  - `dev-api`
  - `dev-web`
  - `dev-worker`
  - `lint-api`
  - `test-api`
  - `gen-contracts`
- 验收：
  - 常用操作不需要手工记长命令

### 5.6 `package.json`

- 动作：`新建`
- 对应 Story：`S1-1`, `S1-3`, `S1-4`
- 负责人泳道：`Platform`
- 目的：
  - 作为前端工作区根配置
  - 提供 workspace 级脚本
- 最少内容：
  - `private: true`
  - `packageManager`
  - workspace scripts
  - `devDependencies` 中的 workspace 级工具
- 推荐脚本：
  - `web:dev`
  - `contracts:generate`
  - `web:test`
  - `web:lint`
- 验收：
  - 根目录可统一调度前端和合同生成脚本

### 5.7 `pnpm-workspace.yaml`

- 动作：`新建`
- 对应 Story：`S1-1`, `S1-3`, `S1-4`
- 负责人泳道：`Platform`
- 目的：
  - 管理 `apps/*` 和 `packages/*`
- 最少内容：
  - `apps/*`
  - `packages/*`
- 验收：
  - `pnpm` 能正确识别工作区

## 6. 基础设施文件清单

### 6.1 `infra/docker/docker-compose.yml`

- 动作：`新建`
- 对应 Story：`S1-2`
- 负责人泳道：`Platform`
- 目的：
  - 一键启动本地依赖
- 至少包含服务：
  - `postgres`
  - `redis`
  - `temporal`
  - `temporal-ui`
  - `minio`
- 必须明确：
  - 端口
  - volume
  - healthcheck
  - 依赖关系
- 验收：
  - 本地依赖可一键拉起
  - 数据卷可复用

### 6.2 `infra/docker/README.md`

- 动作：`新建`
- 对应 Story：`S1-2`
- 负责人泳道：`Platform`
- 目的：
  - 说明 compose 中各服务用途和默认端口
- 验收：
  - 平台外成员也知道每个依赖是干什么的

## 7. 合同包文件清单

### 7.1 `packages/contracts/package.json`

- 动作：`新建`
- 对应 Story：`S1-4`
- 负责人泳道：`BE-API`
- 目的：
  - 管理合同生成依赖和脚本
- 最少脚本：
  - `generate`
  - `clean`
  - `typecheck`
- 验收：
  - 合同生成是独立包能力，不耦合在前端工程里

### 7.2 `packages/contracts/README.md`

- 动作：`新建`
- 对应 Story：`S1-4`
- 负责人泳道：`BE-API`
- 目的：
  - 说明合同来源、生成命令、产物位置
- 验收：
  - 新成员知道类型由谁生成、从哪里生成

### 7.3 `packages/contracts/src/index.ts`

- 动作：`新建`
- 对应 Story：`S1-4`
- 负责人泳道：`BE-API`
- 目的：
  - 统一导出生成后的合同类型或 client
- 验收：
  - 前端只需要从一个入口 import 合同产物

### 7.4 `packages/contracts/scripts/generate.ts`

- 动作：`新建`
- 对应 Story：`S1-4`
- 负责人泳道：`BE-API`
- 目的：
  - 调用 OpenAPI 生成逻辑
  - 统一输入为根目录 `openapi-v1-initial.yaml`
- 验收：
  - 合同生成不依赖手工操作

## 8. 前端应用文件清单

### 8.1 `apps/web/package.json`

- 动作：`新建`
- 对应 Story：`S1-3`
- 负责人泳道：`FE`
- 目的：
  - 管理 Next.js 前端依赖和脚本
- 最少脚本：
  - `dev`
  - `build`
  - `start`
  - `lint`
  - `test`
- 验收：
  - 前端工程可独立启动和测试

### 8.2 `apps/web/tsconfig.json`

- 动作：`新建`
- 对应 Story：`S1-3`
- 负责人泳道：`FE`
- 目的：
  - 固定 TS 编译选项和路径别名
- 验收：
  - 前端路径别名和类型检查基线稳定

### 8.3 `apps/web/next.config.ts`

- 动作：`新建`
- 对应 Story：`S1-3`
- 负责人泳道：`FE`
- 目的：
  - 固定 Next.js 运行配置
  - 预留服务端实验能力和安全头部配置入口
- 验收：
  - 前端运行配置独立且后续可扩展

### 8.4 `apps/web/src/app/layout.tsx`

- 动作：`新建`
- 对应 Story：`S1-3`
- 负责人泳道：`FE`
- 目的：
  - 定义全局布局、字体、provider 注入点
- 验收：
  - 页面有统一壳层和 providers

### 8.5 `apps/web/src/app/page.tsx`

- 动作：`新建`
- 对应 Story：`S1-3`
- 负责人泳道：`FE`
- 目的：
  - 临时主页，可重定向到 `/events` 或显示项目入口
- 验收：
  - 根路径可访问

### 8.6 `apps/web/src/app/error.tsx`

- 动作：`新建`
- 对应 Story：`S1-3`
- 负责人泳道：`FE`
- 目的：
  - 全局错误边界页面
- 验收：
  - 服务端或客户端异常有统一兜底页

### 8.7 `apps/web/src/app/unauthorized.tsx`

- 动作：`新建`
- 对应 Story：`S1-3`
- 负责人泳道：`FE`
- 目的：
  - 预留未授权页面
- 验收：
  - 后续权限接入时不需要临时补页面

### 8.8 `apps/web/src/components/README.md`

- 动作：`新建`
- 对应 Story：`S1-3`
- 负责人泳道：`FE`
- 目的：
  - 说明组件按域拆分原则
- 最少说明：
  - `event/`
  - `branch/`
  - `group/`
  - `market/`
  - `risk/`
  - `shared/`
- 验收：
  - 后续组件不会按视觉碎片无序堆积

### 8.9 `apps/web/src/server/dal/README.md`

- 动作：`新建`
- 对应 Story：`S1-3`, `S1-4`
- 负责人泳道：`FE`
- 目的：
  - 约束 DAL 只在服务端执行
  - 约束 DAL 只返回安全 DTO
- 验收：
  - 后续页面数据访问边界清晰

### 8.10 `apps/web/src/stores/README.md`

- 动作：`新建`
- 对应 Story：`S1-3`
- 负责人泳道：`FE`
- 目的：
  - 约束哪些状态进入 store，哪些不允许
- 验收：
  - 不会把服务端事实数据塞进长期 client store

### 8.11 `apps/web/src/lib/query-client.ts`

- 动作：`新建`
- 对应 Story：`S1-3`
- 负责人泳道：`FE`
- 目的：
  - 初始化 TanStack Query client
- 验收：
  - Sprint 2 之后可直接接 DAL 和查询缓存

## 9. Workflow Worker 文件清单

### 9.1 `services/workflow-worker/pyproject.toml`

- 动作：`新建`
- 对应 Story：`S1-1`
- 负责人泳道：`Platform`, `BE-Workflow`
- 目的：
  - 建立 worker Python 工程
- 最少依赖：
  - `temporalio`
  - `pydantic`
  - `structlog` 或基础日志库
- 验收：
  - worker 工程可独立安装依赖

### 9.2 `services/workflow-worker/README.md`

- 动作：`新建`
- 对应 Story：`S1-1`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 说明 worker 的定位和当前 Sprint 只做骨架
- 验收：
  - 后续成员不会误以为 Sprint 1 要做完整 workflow

### 9.3 `services/workflow-worker/app/main.py`

- 动作：`新建`
- 对应 Story：`S1-1`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 提供 worker 启动入口
- 当前阶段只需：
  - 初始化配置
  - 连接 Temporal 的预留入口
- 验收：
  - 工程结构成型，后续 Sprint 4 可直接接 workflow

### 9.4 `services/workflow-worker/app/config.py`

- 动作：`新建`
- 对应 Story：`S1-1`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 统一 worker 环境变量读取
- 验收：
  - worker 与 API 共用相似配置风格

## 10. API 服务需更新的文件

### 10.1 `services/api/README.md`

- 动作：`更新`
- 对应 Story：`S1-1`, `S1-5`
- 负责人泳道：`BE-API`
- 目的：
  - 从单纯运行说明升级为开发说明
- 新增内容：
  - 安装依赖
  - 运行 API
  - 执行迁移
  - 运行测试
  - 与根级命令关系
- 验收：
  - API 子目录文档与根 README 一致

### 10.2 `services/api/pyproject.toml`

- 动作：`更新`
- 对应 Story：`S1-5`
- 负责人泳道：`BE-API`
- 目的：
  - 增加开发期依赖和工具配置
- 推荐补充：
  - `pytest`
  - `pytest-asyncio`
  - `httpx`
  - `ruff`
  - 类型检查工具
- 验收：
  - API 测试和静态检查可直接运行

### 10.3 `services/api/tests/conftest.py`

- 动作：`新建`
- 对应 Story：`S1-5`
- 负责人泳道：`QA`, `BE-API`
- 目的：
  - 提供 API 测试 fixture
- 最少内容：
  - app fixture
  - async client fixture
  - test settings fixture
- 验收：
  - 后续 API 测试不需要重复搭测试基座

### 10.4 `services/api/tests/test_healthz.py`

- 动作：`新建`
- 对应 Story：`S1-5`
- 负责人泳道：`QA`
- 目的：
  - 建立最小 API 自动化测试样例
- 验收：
  - CI 至少能跑一个成功的 API 测试

### 10.5 `services/api/tests/test_openapi_contract.py`

- 动作：`新建`
- 对应 Story：`S1-4`, `S1-5`
- 负责人泳道：`QA`
- 目的：
  - 验证服务导出的 OpenAPI 至少可加载
- 验收：
  - 合同文件和运行中导出合同无明显结构错误

## 11. 前端测试与工作区工具文件清单

### 11.1 `apps/web/vitest.config.ts`

- 动作：`新建`
- 对应 Story：`S1-5`
- 负责人泳道：`FE`, `QA`
- 目的：
  - 建立前端单测基线
- 验收：
  - 后续可快速增加 DAL 和组件测试

### 11.2 `apps/web/src/test/setup.ts`

- 动作：`新建`
- 对应 Story：`S1-5`
- 负责人泳道：`FE`, `QA`
- 目的：
  - 统一前端测试环境
- 验收：
  - 前端测试具备统一初始化入口

## 12. CI 文件清单

### 12.1 `.github/workflows/ci.yml`

- 动作：`新建`
- 对应 Story：`S1-5`
- 负责人泳道：`QA`, `Platform`
- 目的：
  - 建立最小 CI
- 最少步骤：
  - checkout
  - 安装 Python 依赖
  - 安装 Node 依赖
  - 运行 API lint
  - 运行 API test
  - 运行前端 typecheck
  - 运行合同生成校验
- 验收：
  - 合并前有最小自动化门禁

## 13. Sprint 1 推荐落地顺序

建议严格按下列顺序执行：

1. 根目录工作区文件
2. `infra/docker`
3. `apps/web`
4. `packages/contracts`
5. `services/workflow-worker`
6. `services/api` 开发基线更新
7. 测试和 CI

原因：

- 没有根目录工作区和依赖编排，后续工程结构无法稳定
- 没有前端和合同包骨架，Sprint 2 之后会继续返工
- 没有测试和 CI，Sprint 2 开始数据库和 API 变动风险会迅速放大

## 14. Sprint 1 合并门槛

Sprint 1 只有在以下条件全部满足时才能视为完成：

1. 新增的目录骨架全部存在
2. `docker compose` 能启动依赖
3. `apps/web` 能启动
4. `packages/contracts` 能生成类型
5. `services/api` 能跑测试
6. CI 能通过最小检查
7. 根 README 和子项目 README 已同步更新

## 15. Sprint 1 输出给 Sprint 2 的交接物

Sprint 1 结束时，必须明确交付给 Sprint 2：

- 工作区结构和命令入口
- 本地数据库和依赖环境
- 合同生成链路
- API 测试基线
- 前端基础运行环境
- worker 工程骨架

这些交接物如果缺任意一个，都会直接拖慢 Sprint 2 的数据事实层建设。
