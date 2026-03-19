# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> 前后端详细技术方案  
> 版本：v1.0  
> 日期：2026-03-17

## 1. 文档目标

这份文档不是系统级概念架构，而是面向研发落地的详细技术方案。目标是把前端、后端、工作流、数据、接口、测试、部署和治理方案具体化，并尽量对齐截至 2026-03-17 的官方推荐实践。

本方案承接：

- [prd.md](/home/zo0043/github/zeroFish/prd.md)
- [solution-architecture.md](/home/zo0043/github/zeroFish/solution-architecture.md)

## 2. 最终技术决策摘要

### 2.1 总体形态

采用：

- 前端：`Next.js App Router + React + TypeScript`
- 后端 API：`FastAPI + Pydantic v2 + SQLAlchemy 2.x`
- 长流程编排：`Temporal`
- 主数据库：`PostgreSQL`
- 检索：`OpenSearch`
- 缓存与限流：`Redis`
- 对象存储：`S3/MinIO`
- 高吞吐时序分析：`ClickHouse`
- 可观测性：`OpenTelemetry + OTel Collector`

### 2.2 关键原则

- `Next.js` 负责 UI、BFF、会话和页面渲染，不承载核心长流程业务。
- `FastAPI` 负责领域 API、命令处理、查询模型、SSE/WS 网关和审计。
- `Temporal` 负责事件建档、分支推演、持续跟踪、重演和实验等耐久流程。
- `PostgreSQL` 作为系统事实源；审计、版本、状态流转必须落库。
- 所有 Agent 输出必须结构化，不能把自由文本作为系统状态。
- P0 阶段优先“模块化单体 + 多进程部署”，不直接拆微服务。

## 3. 现代最佳实践基线

截至 2026-03-17，方案明确采纳以下现代实践：

- `Next.js App Router` 作为默认路由与渲染模型，优先 `Server Components`，仅在必须交互时下沉到 `Client Components`
- `Next.js` 数据安全推荐的 `DAL` 模式，避免把敏感对象直接下发到客户端
- `Next.js` 路由处理器仅作为薄 BFF，不作为重后端替代
- `React` 优先使用 `startTransition`、`useDeferredValue`、`useEffectEvent` 处理重渲染、延迟值和副作用闭包问题
- `FastAPI` 使用 `lifespan` 管理启动/关闭资源，而不是旧式 startup/shutdown 混用
- `Pydantic v2` 在关键边界启用 `strict mode`
- `SQLAlchemy 2.x` 使用显式会话生命周期和短事务
- `Temporal` 对长流程采用 `Worker Versioning + Replay Testing`，而不是直接热更新 workflow 代码
- 全链路 `OpenTelemetry`，统一 trace、metric、log 三条信号

## 4. 仓库与交付形态

推荐单仓库，多应用，多语言工作区。

```text
.
├── apps/
│   └── web/                      # Next.js 前端
├── services/
│   ├── api/                      # FastAPI API 服务
│   ├── workflow-worker/          # Temporal Worker
│   ├── ingestion-worker/         # 采集与标准化 Worker
│   └── evaluator/                # 离线评估与校准任务
├── packages/
│   ├── ui/                       # 前端设计系统
│   ├── contracts/                # OpenAPI 生成的 TS 合同与 DTO
│   └── config/                   # ESLint/TS/Prettier 等共享配置
├── infra/
│   ├── docker/
│   ├── helm/
│   ├── terraform/
│   └── otel/
├── docs/
│   └── adr/                      # 架构决策记录
├── scripts/
└── justfile / Taskfile.yml
```

工程工具建议：

- Node 侧：`pnpm workspace`
- Python 侧：`uv + pyproject.toml`
- 根目录命令编排：`just` 或 `Taskfile`

原因：

- 前端和后端都需要独立、强类型、可缓存的依赖图
- 不建议用单一生态工具硬管另一门语言
- 根目录只负责统一入口，不负责侵入式包管理

## 5. 前端详细技术方案

## 5.1 前端技术栈

- 框架：`Next.js 16 App Router`
- 语言：`TypeScript`
- 运行时：`Node.js` 为主，边缘运行时仅用于极轻量代理
- UI：内部设计系统 + 原子组件
- 图表：`ECharts`
- 图编辑/分支树：`React Flow`
- 数据表：`AG Grid`
- 浏览器端服务端状态：`TanStack Query`
- 本地 UI 状态：`Zustand`
- 表单：
  - 简单表单：原生 `<form>` + `Server Actions` + `useActionState`
  - 复杂交互表单：客户端 schema 校验 + 后端再校验
- 实时：`SSE` 优先，`WebSocket` 仅用于双向强交互场景

## 5.2 前端核心架构原则

### 5.2.1 默认 Server Component

页面壳、首屏数据、权限检查、路由分发和 SEO 元数据默认走 `Server Components`。

客户端组件只用于：

- 大型图表交互
- 拖拽和分支树编辑
- 需要浏览器 API 的能力
- 高频轮询/实时刷新
- 局部乐观更新

### 5.2.2 不在 Server Component 中请求 Route Handler

Server Components 直接调用前端内部 `DAL` 或后端内部 SDK，不先打到 `Route Handler` 再转一次 HTTP。

原因：

- `Next.js` 官方明确不建议 Server Components 通过 Route Handlers 获取数据
- 会多一次无意义的同机 HTTP 往返
- 容易造成缓存、权限和错误处理双重实现

### 5.2.3 明确三层数据边界

1. 前端渲染层
只接收安全 DTO。

2. 前端服务器侧 DAL
负责权限校验、调用后端、剪裁 DTO、做服务端缓存。

3. 后端领域 API
负责真实业务状态、长流程命令、审计和一致性。

## 5.3 前端目录设计

```text
apps/web/src
├── app/
│   ├── (public)/
│   ├── (auth)/
│   ├── (workspace)/
│   │   ├── events/
│   │   ├── experiments/
│   │   ├── portfolio/
│   │   ├── audit/
│   │   └── admin/
│   ├── api/                      # 极薄 BFF / webhook / callback / upload token
│   ├── unauthorized.tsx
│   ├── forbidden.tsx
│   ├── error.tsx
│   └── instrumentation.ts
├── components/
│   ├── event/
│   ├── branch/
│   ├── group/
│   ├── market/
│   ├── risk/
│   └── shared/
├── server/
│   ├── dal/
│   ├── auth/
│   ├── dto/
│   └── clients/
├── hooks/
├── stores/
├── lib/
│   ├── formatters/
│   ├── schemas/
│   ├── telemetry/
│   └── feature-flags/
└── styles/
```

## 5.4 页面与渲染策略

### 5.4.1 事件首页 `/events/[eventId]`

- 渲染模式：动态 SSR
- 数据来源：Server Component 调 `server/dal/events.ts`
- 缓存：`no-store` 或极短 revalidate
- 内容：
  - 事件概览
  - 当前状态
  - 主分支和概率变化
  - 市场基线卡
  - 最新证据

### 5.4.2 推演工作台 `/events/[eventId]/workbench`

- 渲染模式：混合
- 首屏框架和初始数据：Server Component
- 分支树、热力图、矩阵交互：Client Component
- 实时更新：SSE
- 客户端缓存：TanStack Query

### 5.4.3 实验工作台 `/experiments/[experimentId]`

- 渲染模式：动态 SSR + 客户端增强
- 写操作：Server Action 或命令 API
- 执行结果：轮询转 SSE

### 5.4.4 审计回放页 `/audit/replays/[runId]`

- 渲染模式：动态 SSR
- 支持分段流式渲染
- 大块回放数据按区块懒加载

## 5.5 前端状态管理策略

### 5.5.1 状态分层

1. URL 状态
- 时间窗
- 过滤条件
- 选中分支
- 对比模式

2. Server State
- 事件详情
- 分支树
- 群体反应
- 资产热力图
- 风险建议

使用 `TanStack Query` 管理。

3. Client UI State
- 侧栏开关
- 图谱选中节点
- 当前 hover
- 本地临时编辑状态

使用 `Zustand` 管理。

4. Form State
- 登录、注释、实验参数、分支编辑表单

按场景选择原生表单或客户端表单库，不把所有输入都塞进全局 store。

### 5.5.2 React 并发特性使用规范

- `startTransition`
  用于大图表切换、分支切换、重过滤操作，避免阻塞主交互。

- `useDeferredValue`
  用于搜索框、矩阵过滤、长表格筛选，允许 UI 保持旧值直到新值稳定。

- `useEffectEvent`
  用于订阅回调、埋点和 websocket/sse 事件处理，避免 effect 闭包过期。

不建议：

- 默认滥用 `useMemo/useCallback`
- 把所有状态放在一个大 store
- 为了“统一”而让所有数据都走客户端 fetch

## 5.6 前端数据访问与 BFF 边界

### 5.6.1 DAL 规则

`server/dal/*` 是前端的服务器侧数据访问层，必须：

- 只运行在服务端
- 只返回安全 DTO
- 做会话和权限校验
- 不把敏感对象直接传给客户端组件

示例职责：

- `getEventPageDTO(eventId, viewer)`
- `getWorkbenchDTO(eventId, branchId, window)`
- `getPortfolioRiskDTO(portfolioId, eventId)`

### 5.6.2 BFF 使用场景

`Route Handlers` 只用于以下场景：

- OAuth/OIDC 回调
- Webhook 接收
- 上传凭证签发
- 短时 token 签发
- 极薄代理或聚合
- 非页面型公开接口

不用于：

- 承载长时间分析任务
- 作为主业务后端
- 作为 Server Component 的主要数据源

## 5.7 前端认证与授权

### 5.7.1 认证模式

采用企业级 `OIDC/OAuth2`，对接统一身份提供方。

会话建议：

- 服务端设置 `HttpOnly` Cookie
- `Secure`、`SameSite=Lax/Strict`、显式 `Max-Age`
- 不在客户端持久化 access token

### 5.7.2 授权模式

采用 `RBAC + 属性约束`：

- 角色：研究员、投资经理、风控、管理员、审计员
- 属性：机构、desk、国家覆盖、资产覆盖、环境

授权检查位置：

- 页面入口：粗粒度
- DAL：中粒度
- 后端 API：最终强制

不能只在前端做权限控制。

## 5.8 前端缓存策略

### 5.8.1 页面缓存

- 事件工作台、推演页、审计页：默认动态，不做全页长缓存
- 枚举、国家、资产字典、群体模板元数据：标签缓存
- 低频公共页面：静态或 ISR

### 5.8.2 数据缓存

- 服务端读取：按 DTO 级别做标签缓存和短 TTL
- 客户端读取：TanStack Query 管理 staleTime / gcTime
- 变更后：优先 `revalidateTag` + 客户端 query invalidation

### 5.8.3 实时失效

SSE 消息驱动前端做精确失效，而不是全页刷新。

例如：

- `event.updated`
- `branch.probability.changed`
- `reaction.snapshot.created`
- `operation.completed`

## 5.9 前端实时交互

### 5.9.1 首选 SSE

SSE 用于：

- 事件时间线滚动更新
- 分析任务进度
- 分支概率变化
- 风险建议状态变化

原因：

- 单向推送足够覆盖大多数场景
- 实现和审计都比 WebSocket 简单
- 与查询失效协作更直接

### 5.9.2 WebSocket 仅用于强双向

只在以下场景启用：

- 多人协作批注
- 实时共同编辑分支树
- 需要双向交互的控制台

## 5.10 前端可观测性

### 5.10.1 服务端

使用 `instrumentation.ts`：

- 初始化 OpenTelemetry
- 设置服务名、环境、版本
- 关联请求 trace

### 5.10.2 客户端

使用 `instrumentation-client.ts`：

- 启动错误监控
- 路由切换埋点
- 关键性能 mark

要求：

- 初始化逻辑足够轻
- 不在这里加载重型 SDK
- 客户端埋点默认脱敏

## 5.11 前端安全基线

- 采用 `server-only` 标记所有服务端专用模块
- DAL 只返回 DTO，不返回数据库实体
- 所有 Server Actions 当作公开 HTTP 端点对待
- 所有入参都要重新校验，不信任 search params / headers / form data
- 打开 CSP
- 在需要时启用 Next.js `experimental.taint`
- 多实例自托管时固定 `NEXT_SERVER_ACTIONS_ENCRYPTION_KEY`
- 反向代理场景配置 `serverActions.allowedOrigins`

## 5.12 前端测试策略

- 单元测试：`Vitest`
- 组件测试：`Vitest + Testing Library`
- 端到端：`Playwright`
- API Mock：`MSW`
- 视觉回归：关键工作台做快照对比

重点测试对象：

- 权限边界
- 过滤和 URL 状态同步
- SSE 更新后 query 失效逻辑
- 大图表性能退化
- 多版本输出切换

## 6. 后端详细技术方案

## 6.1 后端运行时拓扑

P0-P1 推荐多进程、单代码库、多部署单元：

1. `api`
- FastAPI HTTP API
- SSE / WebSocket
- 鉴权、DTO、命令入口

2. `workflow-worker`
- Temporal worker
- Workflow + Activity 执行
- Agent 编排

3. `ingestion-worker`
- 数据接入
- 去重、清洗、标准化
- 内容提取

4. `evaluator`
- 离线评估
- 校准
- 回放和报表

这样做的好处：

- 仍然保持模块化单体代码结构
- 运行时可以按资源类型独立扩缩容
- 不在 P0 过早引入服务间强网络边界

## 6.2 后端代码分层

每个领域模块按四层组织：

```text
services/api/app
├── api/                  # FastAPI routers, dependencies, DTOs
├── application/          # use cases / command handlers / query handlers
├── domain/               # entities, value objects, policies
├── infrastructure/       # db, search, queue, llm, storage adapters
└── tests/
```

禁止：

- router 直接写 SQL
- domain 依赖 FastAPI
- Activity 直接修改任意业务状态而不经过 application service

## 6.3 后端技术栈

- 语言：`Python 3.12+`
- Web：`FastAPI`
- 校验：`Pydantic v2`
- ORM/SQL：`SQLAlchemy 2.x`
- Migration：`Alembic`
- 工作流：`Temporal Python SDK`
- HTTP 客户端：异步客户端
- 搜索：`OpenSearch`
- 缓存：`Redis`
- 主库：`PostgreSQL`
- 时序/分析：`ClickHouse`
- 对象存储：`S3/MinIO`
- 观测：`OpenTelemetry`

## 6.4 FastAPI 应用设计

### 6.4.1 生命周期

使用 `lifespan` 初始化和释放：

- DB engine
- Redis pool
- OpenSearch client
- OTel exporter
- model gateway client

不再继续堆 `startup/shutdown` 事件。

### 6.4.2 路由组织

按领域拆 `APIRouter`：

- `events`
- `branches`
- `evidence`
- `groups`
- `narratives`
- `pricing`
- `market`
- `advice`
- `experiments`
- `operations`
- `audit`
- `portfolio`
- `auth`

### 6.4.3 依赖注入

统一依赖：

- `get_request_context`
- `get_db_session`
- `get_current_principal`
- `require_role(...)`
- `get_workspace`
- `get_idempotency_key`

所有依赖必须可测试、可替换。

## 6.5 API 风格与接口协议

### 6.5.1 API 规范

- 前缀：`/api/v1`
- 资源风格：REST 为主
- 长任务：`202 Accepted + operation resource`
- 分页：cursor-based
- 时间：RFC3339 UTC
- 错误：统一错误对象
- 命令：支持 `Idempotency-Key`

错误格式建议：

```json
{
  "code": "EVENT_NOT_FOUND",
  "message": "Event not found",
  "details": {},
  "request_id": "req_123"
}
```

### 6.5.2 查询接口

示例：

- `GET /api/v1/events`
- `GET /api/v1/events/{event_id}`
- `GET /api/v1/events/{event_id}/timeline`
- `GET /api/v1/events/{event_id}/branches`
- `GET /api/v1/events/{event_id}/group-reactions`
- `GET /api/v1/events/{event_id}/pricing-state`
- `GET /api/v1/events/{event_id}/market-impacts`
- `GET /api/v1/events/{event_id}/advice`
- `GET /api/v1/operations/{operation_id}`

### 6.5.3 命令接口

示例：

- `POST /api/v1/events`
- `POST /api/v1/events/{event_id}/re-evaluate`
- `POST /api/v1/events/{event_id}/experiments`
- `POST /api/v1/events/{event_id}/branches`
- `POST /api/v1/events/{event_id}/annotations`
- `POST /api/v1/operations/{operation_id}/cancel`

长任务命令返回：

```json
{
  "operation_id": "op_123",
  "status": "accepted",
  "workflow_id": "wf_event_123_replay_7"
}
```

### 6.5.4 流式接口

SSE：

- `GET /api/v1/stream/events/{event_id}`
- `GET /api/v1/stream/operations/{operation_id}`

消息示例：

```text
event: operation.progress
data: {"operation_id":"op_123","stage":"market_mapping","progress":72}
```

WebSocket：

- `GET /api/v1/ws/collaboration/{workspace_id}`

默认不让业务主链依赖 WebSocket。

## 6.6 Pydantic v2 使用规范

### 6.6.1 严格模式

以下边界默认严格：

- 外部 API 入参
- Webhook 载荷
- Worker/Activity 结构化输入
- Agent 输出解析

内部某些兼容层可以保留宽松模式，但必须显式标注。

### 6.6.2 DTO 规则

分三类模型：

- `CommandModel`
- `QueryDTO`
- `PersistenceModel`

不要把 ORM 实体直接作为 API 输出。

## 6.7 SQLAlchemy 2.x 与事务边界

### 6.7.1 会话规则

- 一个请求一个 session
- 一个后台任务一个 session
- 不跨并发任务共享同一个 `Session/AsyncSession`
- 短事务，明确 commit/rollback

### 6.7.2 查询规则

- 查询接口返回 DTO，不返回 ORM 实体集合给上层拼装
- 大列表走投影查询
- 复杂 read model 可直接写 SQL 或视图，不强行 ORM 化

## 6.8 Temporal 工作流设计

## 6.8.1 Temporal 在本系统中的职责

Temporal 负责所有耐久、可重放、可恢复、可版本化的长流程：

- 事件首次建档
- 证据增量更新
- 分支重算
- 群体推演
- 定价状态判断
- 市场传导生成
- 建议卡生成
- 反事实实验
- 定时复核

不负责：

- 普通同步 API
- 高频只读查询
- UI 级小型交互逻辑

## 6.8.2 Workflow/Activity 拆分

Workflow 负责：

- 业务顺序
- 状态编排
- 重试边界
- 定时等待
- 人工信号

Activity 负责：

- 调 LLM
- 调搜索
- 调行情服务
- 调对象存储
- 文本抽取
- 特征计算

## 6.8.3 安全部署

严格采用：

- `Worker Versioning`
- `Replay Testing`
- 双阶段发布：`verify -> run`

不建议在本项目早期打开 eager start 优化，因为官方文档明确指出它不尊重 Worker Versioning；本项目更重兼容性和可审计性，不优先追求几十毫秒启动收益。

## 6.8.4 Workflow 结构示例

```text
EventLifecycleWorkflow
├── IngestEvidenceActivity
├── NormalizeEvidenceActivity
├── UpdateBaselineContextActivity
├── BuildScenarioTreeActivity
├── RunActorModelActivity
├── RunGroupSimulationActivity x N
├── RunNarrativeAnalysisActivity
├── RunPricingAssessmentActivity
├── RunMarketMappingActivity
├── RunAdviceGenerationActivity
├── PersistSnapshotsActivity
└── PublishDomainEventsActivity
```

## 6.9 Agent 与模型网关设计

### 6.9.1 基本原则

- LLM 不是系统状态机
- Workflow 才是状态机
- Agent 只负责受控认知任务

### 6.9.2 Agent 输出协议

所有 Agent 必须输出 JSON Schema 对齐对象：

- `ActorAssessment`
- `GroupReaction`
- `NarrativeCluster`
- `PricingStateAssessment`
- `AdviceDraft`

### 6.9.3 模型网关

建议建立统一 `model-gateway` 抽象，职责：

- 提供商路由
- 超时/重试
- 限流
- 成本预算
- 模型版本标签
- 结构化输出校验
- Prompt/Response 审计摘要

### 6.9.4 Prompt 治理

- Prompt 模板版本化
- 上下文拼装逻辑代码化
- 模型升级走离线评估
- 高风险产出需要人工复核

## 6.10 数据存储方案

## 6.10.1 PostgreSQL

作为事实源，保存：

- 事件主档
- 状态流转
- 分支树
- 群体模板
- 群体状态快照
- 群体反应快照
- 建议卡
- 操作记录
- 审计日志元数据

建议 schema 划分：

- `identity`
- `event_core`
- `evidence`
- `scenario`
- `analysis`
- `advice`
- `audit`

## 6.10.2 OpenSearch

保存：

- 官方文本
- 新闻快讯
- 社交内容
- 研究报告
- 证据倒排索引
- 混合检索索引

用于：

- 关键词检索
- 过滤聚合
- 语义增强召回

## 6.10.3 Redis

用于：

- 短期缓存
- 速率限制
- 分布式锁
- SSE fanout 辅助
- 幂等键短存

不作为事实源。

## 6.10.4 ClickHouse

建议从 P1 开始承载：

- 行情时间序列镜像
- 高频衍生指标
- 系统埋点
- LLM 调用分析
- SSE/任务进度事件分析

如果 P0 数据量有限，可以先不上生产强依赖，但接口层要预留。

## 6.10.5 图关系

P0-P1 不强制单独引入图数据库。

先用 PostgreSQL 表达：

- 事件节点
- 因果边
- 行动体关系
- 供应链影响边

只有当跨层多跳遍历和图算法成为瓶颈时，再引入专门图引擎。

这比一开始就维护 `PostgreSQL + OpenSearch + ClickHouse + Graph DB` 更稳妥。

## 6.10.6 对象存储

用于：

- 原始公告
- PDF
- 报告导出物
- 回放快照
- 结构化归档结果

所有对象都必须保存：

- source_id
- checksum
- classification
- retention_policy

## 6.11 数据接入与标准化

### 6.11.1 流程

```text
连接器采集 -> Raw Inbox -> 内容抽取 -> 标准化 -> 去重 -> 证据分级 ->
事件聚合 -> 写入事实库 -> Outbox -> 触发 Workflow
```

### 6.11.2 去重规则

组合使用：

- 来源 ID
- 文本 hash
- 标题+时间窗口相似度
- URL canonicalization
- 语义相似度

### 6.11.3 证据治理

证据类型至少包含：

- `supporting`
- `counter`
- `unverified`
- `retracted`
- `high_noise`

## 6.12 安全与合规

### 6.12.1 身份与权限

- 前端和 API 统一 OIDC
- 内部服务用 mTLS 或工作负载身份
- API 做最终权限校验
- 高风险事件输出进入人工复核队列

### 6.12.2 数据保护

- 敏感字段加密或脱敏
- Prompt 上下文过滤内部敏感标识
- 日志默认不记录原始密钥和完整敏感正文
- 证据原文访问按最小权限控制

### 6.12.3 审计

审计日志必须 append-only：

- 谁发起了什么操作
- 触发了哪个 workflow
- 生成了哪个版本
- 谁 override 了结果
- override 理由是什么

## 6.13 可观测性

## 6.13.1 Trace

贯穿：

- 浏览器导航
- Next.js 服务端渲染
- BFF 调用
- FastAPI 请求
- Temporal workflow/activity
- LLM 网关调用
- OpenSearch / PostgreSQL / Redis / S3

统一上下文字段：

- `request_id`
- `trace_id`
- `workspace_id`
- `event_id`
- `branch_id`
- `workflow_id`
- `operation_id`

## 6.13.2 Metrics

核心指标：

- API P50/P95/P99
- Server Action 失败率
- Workflow 成功率
- Activity 重试率
- 证据接入延迟
- 分支重算时长
- SSE 活跃连接数
- 模型调用成本和超时率

## 6.13.3 Logs

- 全量 JSON 结构化日志
- 严格区分业务日志、审计日志、技术日志
- 不允许把整段 LLM 原始上下文直接打入普通应用日志

## 6.14 测试策略

### 6.14.1 后端测试层次

- 单元测试：领域规则、校验器、映射器
- 集成测试：数据库、搜索、缓存、对象存储适配器
- API 测试：FastAPI + `httpx.AsyncClient`
- Workflow 测试：Temporal test server
- Replay 测试：升级前回放历史 workflow
- 负载测试：关键查询、SSE、推演任务入口

### 6.14.2 重点测试对象

- 事件状态机
- 分支概率更新
- 幂等命令
- 证据冲突治理
- Agent 结构化输出解析失败路径
- 人工复核与 override

## 7. 前后端边界契约

## 7.1 类型合同

后端 FastAPI 输出 OpenAPI。

前端必须使用生成的类型合同和客户端，不允许大量手写重复 DTO。

## 7.2 DTO 原则

- 面向页面/组件设计 DTO
- 不直接暴露 persistence schema
- 只返回客户端需要的字段

## 7.3 版本策略

- 外部 API：`/api/v1`
- DTO breaking change 必须走版本或兼容层
- 前后端合同变更必须有 CI 检查

## 8. 基础设施与部署方案

## 8.1 部署单元

- `web`
- `api`
- `workflow-worker`
- `ingestion-worker`
- `evaluator`
- `postgres`
- `redis`
- `opensearch`
- `clickhouse`
- `otel-collector`

## 8.2 环境

- `dev`
- `staging`
- `prod`

要求：

- `staging` 具备真实工作流、真实鉴权链路、精简真实数据
- `prod` 发布前必须经过 replay 验证

## 8.3 发布策略

### API

- 常规蓝绿或滚动发布
- DB migration 前向兼容

### Worker

- 先 verify 模式做 replay
- 再少量 canary worker
- 再扩大流量

### Web

- Preview 环境
- 主干合并后自动部署 staging

## 9. CI/CD 与工程质量门禁

## 9.1 前端流水线

- 类型检查
- Lint
- 单元测试
- 组件测试
- Playwright smoke
- bundle size 预算

## 9.2 后端流水线

- Ruff / format
- 类型检查
- Pytest
- OpenAPI diff
- Alembic migration check
- Temporal replay test

## 9.3 安全门禁

- 依赖漏洞扫描
- 容器镜像扫描
- secret scanning
- IaC 扫描

## 10. 落地实施顺序

## 10.1 第一阶段

- 建立仓库结构
- 搭建 Next.js 16 基础前端
- 搭建 FastAPI 基础 API
- 搭建 PostgreSQL / Redis / OpenSearch
- 定义核心 8 个对象 schema
- 打通认证

## 10.2 第二阶段

- 打通 Temporal
- 完成事件建档、分支树、群体快照、定价状态
- 完成事件首页和工作台首版
- 完成 SSE 进度流

## 10.3 第三阶段

- 完成实验工作台
- 完成审计回放
- 完成组合风险映射 lite
- 建立评估和 replay 发布链

## 11. 最终建议

这套系统最容易犯的错误有三个：

1. 让 `Next.js Route Handlers` 变成半个后端
2. 让 LLM 自由讨论结果变成系统状态
3. 一开始就引入过多基础设施，把复杂度放在运维而不是业务模型

因此最终建议是：

- 前端坚持 `App Router + Server First + Thin BFF`
- 后端坚持 `FastAPI Domain API + Temporal Durable Workflow`
- 数据坚持 `PostgreSQL 事实源 + OpenSearch 检索 + Redis 临时态`
- 长流程坚持 `结构化状态 + Replay + Versioning`
- 安全坚持 `DAL + DTO + 多层授权 + 审计留痕`

如果这几个原则守住，后续无论加组合风险映射、跨事件不变量发现还是更复杂的多 Agent 推演，都能沿着同一条技术主线扩展，而不会推倒重来。

## 12. 官方实践参考

本方案重点参考了以下官方文档中的推荐模式：

- Next.js App Router: <https://nextjs.org/docs/app>
- Next.js Data Security: <https://nextjs.org/docs/app/guides/data-security>
- Next.js Backends for Frontends: <https://nextjs.org/docs/app/guides/backend-for-frontend>
- Next.js Authentication: <https://nextjs.org/docs/app/guides/authentication>
- Next.js instrumentation: <https://nextjs.org/docs/app/guides/instrumentation>
- React `useDeferredValue`: <https://react.dev/reference/react/useDeferredValue>
- React `useTransition`: <https://react.dev/reference/react/useTransition>
- React `useEffectEvent`: <https://react.dev/reference/react/useEffectEvent>
- FastAPI Lifespan: <https://fastapi.tiangolo.com/advanced/events/>
- FastAPI Bigger Applications: <https://fastapi.tiangolo.com/tutorial/bigger-applications/>
- FastAPI Async Tests: <https://fastapi.tiangolo.com/advanced/async-tests/>
- Pydantic Strict Mode: <https://docs.pydantic.dev/latest/concepts/strict_mode/>
- SQLAlchemy Session Basics: <https://docs.sqlalchemy.org/en/20/orm/session_basics.html>
- Temporal Python SDK: <https://docs.temporal.io/develop/python>
- Temporal Worker Deployments: <https://docs.temporal.io/production-deployment/worker-deployments>
