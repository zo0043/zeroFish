# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> 周度实施计划  
> 版本：v1.0  
> 日期：2026-03-18

## 1. 文档目的

把前面已经讨论完成的 P0 实施路线，收敛为一份可直接执行的 8 周开发计划。

这份文档承接：

- [prd.md](/home/zo0043/github/zeroFish/prd.md)
- [solution-architecture.md](/home/zo0043/github/zeroFish/solution-architecture.md)
- [frontend-backend-technical-solution.md](/home/zo0043/github/zeroFish/frontend-backend-technical-solution.md)
- [implementation-spec.md](/home/zo0043/github/zeroFish/implementation-spec.md)

## 2. 当前基线

当前仓库状态：

- 已有 `services/api` 初版骨架
- 已有 OpenAPI 初版合同
- 已有 Alembic + SQLAlchemy 2.x 的首批核心表
- 已有 `events / branches / operations` 等路由骨架

当前主要缺口：

- 尚未形成单仓多应用结构
- 尚未落地 `evidence / analysis / advice / read_models / outbox`
- 多数长流程仍未接入 Temporal
- 多数分析接口仍为 placeholder 或空实现
- 尚未落地前端 `apps/web`
- 尚未形成完整测试、鉴权、审计和 staging 验收链路

## 3. P0 目标

8 周后，P0 需要至少满足以下闭环：

1. 可创建事件，并以异步命令方式启动 intake
2. 可生成事件版本、主分支和备选分支
3. 可附加证据并触发重评估
4. 可展示 8 类群体反应矩阵
5. 可展示定价状态、市场影响热力图和建议卡
6. 事件首页和工作台只读取 projection
7. 操作状态和核心事件更新可通过 SSE 推送
8. 具备认证授权、审批留痕、审计查询和基础自动化测试

## 4. 周度总览

| 周次 | 核心目标 | 关键结果 |
|---|---|---|
| 第 1 周 | 工程基线 | 单仓结构、本地环境、合同生成、CI 基线 |
| 第 2 周 | 数据事实层 | P0 数据表、迁移、seed、projection/outbox 基础 |
| 第 3 周 | 核心 API | 事件、证据、分支、操作、分析查询真实化 |
| 第 4 周 | 工作流与异步化 | Temporal、workflow、projection updater、SSE |
| 第 5 周 | 分析引擎 P0 | 群体状态、群体反应、定价状态、市场影响、建议卡 |
| 第 6 周 | 前端 MVP | 事件首页、工作台、审计页、操作页、SSE 前端接入 |
| 第 7 周 | 权限与治理 | OIDC、RBAC、审批流、审计、可观测性 |
| 第 8 周 | 测试与验收 | 自动化测试补齐、压测、staging 联调、P0 验收 |

## 5. 第 1 周：工程基线周

### 周目标

把当前仓库从“单个 API 骨架”升级成“可持续开发的单仓工程”。

### Day 1

- 建立单仓目录骨架：
  - `apps/web`
  - `services/api`
  - `services/workflow-worker`
  - `packages/contracts`
  - `infra/docker`
- 补根目录：
  - `README.md`
  - `.editorconfig`
  - `.gitignore`
  - `.env.example`
- 约定统一任务入口，建议 `justfile`

### Day 2

- 在 `infra/docker` 落本地依赖编排：
  - `postgres`
  - `redis`
  - `temporal`
  - `temporal-ui`
  - `minio`
- 统一环境变量命名：
  - PostgreSQL DSN
  - Redis DSN
  - Temporal namespace
  - 对象存储 endpoint

### Day 3

- 初始化 `apps/web`
- 技术栈固定：
  - `Next.js App Router`
  - `TypeScript`
  - `TanStack Query`
  - `Zustand`
- 初始化 `packages/contracts`

### Day 4

- 把 `openapi-v1-initial.yaml` 接入生成流程
- 生成 TS 类型和轻量 client
- 在前端接入最小 DAL 骨架
- 在后端补 OpenAPI 校验命令

### Day 5

- 为 `services/api` 补测试基础设施：
  - `pytest`
  - 异步测试基线
  - 测试数据库 fixture
- 为前端补测试基线：
  - `vitest` 或 `playwright`
- 新增最小 CI 流水线

### Day 6

- 对现有 API 代码做第一轮目录重构准备
- 预拆域目录：
  - `events`
  - `branches`
  - `operations`
- 保持行为不变，只为后续实现做结构准备

### Day 7

- 工程基线验收
- 输出开发者启动说明
- 修正命名、端口、依赖、环境变量问题

### 周交付物

- 单仓结构落地
- 本地依赖编排完成
- 前端项目初始化完成
- 合同生成链路打通
- CI 基线可用

### 周验收标准

- API、Web、Worker 都能本地启动
- OpenAPI 合同可生成前端类型
- CI 能跑通最小静态检查和测试

## 6. 第 2 周：数据事实层周

### 周目标

补齐 P0 数据事实模型，建立 projection 和 outbox 基础。

### Day 1

- 冻结 P0 表清单
- 确认新增 schema：
  - `evidence`
  - `analysis`
  - `advice`
  - `read_models`

### Day 2

- 编写第二版 Alembic 迁移
- 新增核心表：
  - `evidence_items`
  - `evidence_claims`
  - `evidence_claim_relations`
  - `baseline_context_snapshots`
  - `group_templates`
  - `group_state_snapshots`
  - `group_reactions`
  - `pricing_state_assessments`
  - `market_impacts`
  - `advice_cards`
  - `audit_logs`
  - `outbox_events`
  - `event_dashboard_projection`
  - `event_workbench_projection`

### Day 3

- 为新增表补 SQLAlchemy 2.x ORM 模型
- 补唯一约束、索引、外键
- 明确 append-only 表和普通事实表边界

### Day 4

- 初始化 8 类群体模板 seed
- 模板字段最少包含：
  - `group_code`
  - `name`
  - `objective`
  - `risk_preference`
  - `reaction_lag`
  - `constraints`
  - `error_patterns`

### Day 5

- 设计 projection 表结构
- `event_dashboard_projection` 聚合：
  - 事件状态
  - 最新版本号
  - 主分支摘要
  - 基线摘要
  - 最新变更摘要
- `event_workbench_projection` 聚合：
  - 分支树摘要
  - 群体矩阵摘要
  - 定价状态摘要
  - 热力图摘要
  - 建议摘要

### Day 6

- 建立 outbox 事件模型
- 第一批事件类型固定为：
  - `event.created`
  - `event.version.created`
  - `event.state.changed`
  - `branch.updated`
  - `group.reaction.created`
  - `pricing.assessment.created`
  - `advice.review.changed`
  - `operation.progress`
  - `operation.completed`

### Day 7

- 补数据库测试：
  - 迁移升级/回滚
  - 唯一约束
  - 外键约束
  - seed 幂等
  - 索引存在性

### 周交付物

- PostgreSQL P0 事实模型齐备
- ORM 与迁移保持对齐
- 8 类群体模板落库
- projection/outbox 表准备完成

### 周验收标准

- 空库可升级到最新 head
- 数据表结构稳定，可支持第 3 周业务实现

## 7. 第 3 周：P0 API 实现周

### 周目标

把当前 FastAPI 骨架替换成真实业务 API。

### Day 1

- 拆分应用层代码
- 建议目录：
  - `application/events/commands.py`
  - `application/events/queries.py`
  - `application/branches/commands.py`
  - `application/analysis/queries.py`
  - `application/advice/commands.py`
  - `application/operations/service.py`
- 引入 repository 层

### Day 2

- 重写 `POST /api/v1/events`
- 行为改为：
  - 创建 `operation=accepted`
  - 启动 `EventIntakeWorkflow`
  - 返回 `202 + operation_id + workflow_id`
- 保留幂等键语义

### Day 3

- 实现事件查询接口：
  - `GET /events`
  - `GET /events/{event_id}`
  - `GET /events/{event_id}/versions`
  - `GET /events/{event_id}/timeline`
  - `GET /operations/{operation_id}`

### Day 4

- 实现 `POST /events/{event_id}/evidence`
- P0 支持：
  - 手工文本录入
  - URL/来源元数据录入
- 同步落库：
  - `evidence_items`
  - `evidence_claims`
  - `audit_logs`
  - `outbox_events`

### Day 5

- 实现分支管理：
  - `GET /events/{event_id}/branches`
  - `POST /events/{event_id}/branches`
  - `PATCH /events/{event_id}/branches/{branch_id}`
- 强制约束：
  - 单事件仅一个主分支
  - `parent_branch_id` 必须属于同一事件
  - 概率范围必须校验

### Day 6

- 实现事件控制命令：
  - `POST /events/{event_id}/re-evaluate`
  - `POST /events/{event_id}/freeze`
  - `POST /events/{event_id}/resume`
  - `POST /operations/{operation_id}/cancel`

### Day 7

- 实现分析查询接口最小真实版本：
  - `GET /events/{event_id}/dashboard`
  - `GET /events/{event_id}/workbench`
  - `GET /events/{event_id}/group-reactions`
  - `GET /events/{event_id}/pricing-state`
  - `GET /events/{event_id}/market-impacts`
  - `GET /events/{event_id}/advice`

### 周交付物

- 事件、证据、分支、操作 API 可用
- 分析查询接口不再依赖 placeholder
- 应用层完成第一次按领域拆分

### 周验收标准

- `attachEvidence` 不再是未实现
- `createEvent` 不再同步伪异步完成
- P0 核心路由都能真实返回结构化数据

## 8. 第 4 周：Workflow 与异步化周

### 周目标

把关键命令链路全部接入 Temporal、outbox 和 projection。

### Day 1

- 初始化 `services/workflow-worker`
- 接入 Temporal Python SDK
- 定义 workflow 模块和输入输出类型

### Day 2

- 实现 `EventIntakeWorkflow`
- 职责：
  - 创建 v1 版本
  - 初始化主分支和备选分支
  - 初始化 baseline
  - 触发首轮分析
  - 更新 operation 状态

### Day 3

- 实现 `EventReplayWorkflow`
- 输入：
  - `event_id`
  - `based_on_version_id`
  - `reason_code`
  - `requested_by`
- 输出：
  - 新版本
  - 新一轮分析结果
  - projection refresh

### Day 4

- 实现最小版 `EventLifecycleWorkflow`
- 第一批 signal：
  - `add_evidence`
  - `freeze_event`
  - `resume_event`
  - `request_replay`
- 第一批 query：
  - `get_current_status`
  - `get_latest_version_id`
  - `get_latest_operation_id`

### Day 5

- 实现第一批 Activity：
  - `LinkEvidenceToEventActivity`
  - `SnapshotBaselineContextActivity`
  - `BuildScenarioTreeActivity`
  - `SnapshotGroupStatesActivity`
  - `RunGroupReactionActivity`
  - `RunPricingAssessmentActivity`
  - `RunMarketImpactMappingActivity`
  - `GenerateAdviceDraftsActivity`
  - `PersistAnalysisVersionActivity`

### Day 6

- 实现 outbox consumer 和 projection updater
- 刷新：
  - `event_dashboard_projection`
  - `event_workbench_projection`
- 强制 `dashboard/workbench` 查询只读 projection

### Day 7

- 实现 SSE 真正接到 outbox/projection 事件
- 固定事件类型：
  - `event.version.created`
  - `event.status.changed`
  - `branch.updated`
  - `pricing.assessment.created`
  - `advice.review.changed`
  - `operation.progress`
  - `operation.completed`

### 周交付物

- `workflow-worker` 可运行
- intake/replay/lifecycle 三类 workflow 最小可用
- projection 和 SSE 可用

### 周验收标准

- 长任务由 workflow 驱动
- `dashboard/workbench` 已改为 projection 读取
- operation 状态能真实反映工作流进度

## 9. 第 5 周：分析引擎 P0 周

### 周目标

让系统真正产生“多群体行为预测 + 市场传导 + 决策建议”。

### Day 1

- 固化 8 类群体模板字段和默认参数
- 引入模板版本机制

### Day 2

- 实现 `GroupStateSnapshot` 生成逻辑
- 每个群体快照至少输出：
  - 当前姿态
  - 拥挤度判断
  - 被迫交易概率
  - 主要约束
  - 反应窗口

### Day 3

- 实现 `RunGroupReactionActivity`
- 输出结构化 `group_reactions`
- 每条 reaction 至少包含：
  - `group_id`
  - `stance`
  - `confidence`
  - `reaction_window`
  - `forced_action_probability`
  - `trigger_conditions`
  - `constraints`
  - `expected_actions`
  - `market_impact_hint`

### Day 4

- 实现定价状态和市场影响：
  - `RunPricingAssessmentActivity`
  - `RunMarketImpactMappingActivity`
- 定价状态收敛为：
  - `unpriced`
  - `partially_priced`
  - `priced`
  - `overpriced`
- 市场影响覆盖：
  - rates
  - equities
  - fx
  - commodities
  - credit

### Day 5

- 实现 `GenerateAdviceDraftsActivity`
- 建议类型固定：
  - `trade`
  - `hedge`
  - `wait`
  - `abstain`
- 每条建议必须带：
  - 逻辑摘要
  - 触发条件
  - 失效条件
  - 主要风险
  - 置信度
  - 审批状态

### Day 6

- 把分析结果接入 projection
- `event_workbench_projection` 聚合：
  - 分支树摘要
  - 群体矩阵摘要
  - 定价状态摘要
  - 热力图摘要
  - 建议摘要

### Day 7

- 用 2 到 3 个标准场景做分析验收：
  - 央行超预期降息
  - 中东冲突升级导致油价冲击
  - 制裁升级叠加风险偏好收缩

### 周交付物

- 群体状态、群体反应、定价状态、市场影响、建议卡完整落库
- workbench projection 含真实分析摘要

### 周验收标准

- `group-reactions` 不再返回空数组
- `pricing-state` 不再是 placeholder
- `market-impacts` 不再是 placeholder
- `advice` 列表不再为空实现

## 10. 第 6 周：前端 MVP 周

### 周目标

交付事件首页、工作台、审计页和操作页的第一版前端。

### Day 1

- 实现前端路由骨架：
  - `/events`
  - `/events/[eventId]`
  - `/events/[eventId]/workbench`
  - `/events/[eventId]/audit`
  - `/audit/operations/[operationId]`

### Day 2

- 实现 server DAL：
  - `getEventsList`
  - `getEventDashboard`
  - `getEventWorkbench`
  - `getEventAudit`
  - `getOperationDetail`

### Day 3

- 实现 `/events` 和 `/events/[eventId]`
- 页面包含：
  - 事件列表
  - 状态筛选
  - 搜索
  - 主分支卡
  - 基线摘要
  - 最新证据摘要
  - 最新变更摘要

### Day 4

- 实现 `/events/[eventId]/workbench`
- 首批 Client Components：
  - `BranchTreeClient`
  - `GroupReactionMatrixClient`
  - `PricingStateCardClient`
  - `MarketHeatmapClient`
  - `AdviceDrawerClient`

### Day 5

- 实现 `/events/[eventId]/audit` 和 `/audit/operations/[operationId]`
- 审计页最小功能：
  - 版本列表
  - 状态迁移
  - 最近审计动作

### Day 6

- 接入 SSE
- 前端 query invalidation 规则固定：
  - `event.version.created` -> invalidates dashboard/workbench
  - `branch.updated` -> invalidates workbench
  - `operation.progress` -> 更新 operation store
  - `operation.completed` -> 刷新相关 query

### Day 7

- 做前后端联调和体验修正
- 修复：
  - DTO 命名不一致
  - branch/tree 卡顿
  - query key 漂移
  - SSE 重连重复处理
  - 时间与时区显示问题

### 周交付物

- 事件列表页可用
- 事件首页可用
- 工作台 MVP 可用
- 审计页和操作页可用
- SSE 前端接入完成

### 周验收标准

- 研究员可以完成一次从事件查看到工作台分析的完整演示

## 11. 第 7 周：权限与治理周

### 周目标

补齐认证授权、审计治理、审批流程和可观测性。

### Day 1

- 用 OIDC/OAuth2 替换当前 stub principal
- 接入统一会话解析
- 后端提取用户、角色、workspace 信息

### Day 2

- 落地 `RBAC + 属性约束`
- 首批角色：
  - `researcher`
  - `portfolio_manager`
  - `risk_manager`
  - `admin`
  - `auditor`

### Day 3

- 实现 Advice 审批流：
  - `approveAdvice`
  - `rejectAdvice`
- 审批动作写：
  - `audit_logs`
  - `outbox_events`

### Day 4

- 把冻结事件、恢复事件、分支修改、手工 override 全部纳入审计
- 审计记录至少包含：
  - actor
  - action
  - target
  - reason
  - before/after 摘要

### Day 5

- 接入 OpenTelemetry
- 打通：
  - API trace
  - workflow trace
  - outbox consumer trace
  - 前端基础埋点

### Day 6

- 补安全边界：
  - `workspace_id` 强制校验
  - 角色边界测试
  - Advice 审批权限限制
  - 事件/操作查询越权拦截

### Day 7

- 做治理验收
- 核查：
  - 审批是否可追溯
  - 事件冻结是否有审计
  - 越权访问是否被拒绝
  - trace 是否贯穿关键路径

### 周交付物

- OIDC 接入完成
- RBAC 权限矩阵生效
- Advice 审批流可用
- 审计链路完整
- 基础可观测性接入完成

### 周验收标准

- 关键命令都有留痕
- 越权读取和越权审批都被正确拒绝

## 12. 第 8 周：测试、性能与验收周

### 周目标

补齐自动化测试、做性能验证、完成 staging 联调和 P0 验收。

### Day 1

- 补数据库测试：
  - 迁移升级/回滚
  - 约束测试
  - 索引验证

### Day 2

- 补 API 测试：
  - 合同测试
  - 权限测试
  - 幂等测试
  - 分页测试
  - 状态机测试

### Day 3

- 补 Workflow 测试：
  - workflow 单测
  - activity 单测
  - replay 测试
  - signal/query/update 测试

### Day 4

- 补前端测试：
  - 路由权限测试
  - DAL 安全测试
  - query invalidation 测试
  - SSE 集成测试

### Day 5

- 做关键路径压测和容量验证
- 核查：
  - 事件首页加载
  - 工作台 projection 查询
  - 操作页轮询/SSE 压力
  - outbox consumer 刷新延迟

### Day 6

- staging 环境联调
- 端到端演示场景至少覆盖：
  1. 创建事件
  2. 生成版本和分支
  3. 产出群体矩阵、定价状态、建议卡
  4. 附加证据触发重评估
  5. 建议审批并写入审计

### Day 7

- P0 验收和收尾修复
- 输出：
  - 已完成能力清单
  - 未完成能力清单
  - P1 backlog
  - 关键已知风险

### 周交付物

- 四层测试矩阵基本齐备
- 性能与稳定性验证完成
- staging 联调通过
- P0 验收报告完成

### 周验收标准

- 关键路径有自动化覆盖
- staging 可完成完整演示链路
- P0 范围内功能达到可演示、可评审、可继续迭代状态

## 13. 并行分工建议

建议按以下方式并行推进：

- 后端 A：
  - 数据库
  - 仓储层
  - 命令 API
- 后端 B：
  - Temporal
  - outbox
  - projection
  - SSE
- 分析建模：
  - 群体模板
  - 群体反应
  - 定价状态
  - 市场影响
  - 建议卡
- 前端：
  - 页面
  - DAL
  - query key
  - SSE 接入
- 平台/DevOps：
  - 本地环境
  - CI/CD
  - staging
  - 可观测性
- QA：
  - 合同测试
  - 集成测试
  - 回归测试

## 14. P0 完成定义

P0 只有在以下条件全部满足时才算完成：

1. 事件创建、证据附加、重评估全部通过异步命令 + workflow 驱动
2. 事件首页和工作台均读取 projection，而不是跨多表动态拼装
3. 8 类群体反应矩阵可真实展示
4. 定价状态、市场影响热力图和建议卡可真实展示
5. Advice 审批与审计链路可用
6. SSE 能推送关键事件和操作进度
7. OIDC、RBAC、workspace 访问边界生效
8. 数据库、API、workflow、前端四层测试矩阵已落地

## 15. P1 延伸项

以下能力明确不进入当前 8 周 P0 关键路径：

- 深度反事实实验
- 跨事件不变量发现
- 历史事件学习框架
- 复杂供应链图谱
- OpenSearch / ClickHouse / 图数据库 的强依赖落地
- 自动参数校准和长期偏差学习

这些能力统一进入 P1/P2。
