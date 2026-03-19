# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> Sprint Backlog  
> 版本：v1.0  
> 日期：2026-03-18

## 1. 文档目的

把 [weekly-implementation-plan.md](/home/zo0043/github/zeroFish/weekly-implementation-plan.md) 继续下钻为可执行 backlog，便于直接映射到 Jira、Linear 或 GitHub Projects。

本文档默认：

- 每个 Sprint 为 1 周
- 当前目标仅覆盖 P0
- 默认交付顺序不变
- 未进入本文档的事项默认不进入 P0 当前关键路径

## 2. 使用方式

建议按以下方式使用这份 backlog：

1. `Epic` 作为大模块或大里程碑
2. `Story` 作为单周内可独立交付的业务或技术能力
3. `Task` 作为工程师可直接执行的最小实现单元
4. `Acceptance` 作为合并和验收门槛

建议看板字段：

- `ID`
- `Title`
- `Type`
- `Sprint`
- `Owner Lane`
- `Status`
- `Depends On`
- `Acceptance`

## 3. 工作泳道

建议默认分为 6 个泳道：

- `BE-API`
- `BE-Workflow`
- `FE`
- `Data`
- `Platform`
- `QA`

## 4. 完成定义

### 4.1 Story 完成定义

一个 Story 只有在以下条件全部满足时才算完成：

- 代码已合并
- 必要测试已补齐
- 文档或配置同步更新
- 至少一个验收场景已通过
- 没有阻塞下一个 Sprint 的已知缺口

### 4.2 Sprint 完成定义

一个 Sprint 只有在以下条件全部满足时才算完成：

- 本 Sprint 的关键 Story 全部完成
- 跨泳道联调通过
- 没有未记录的回归问题
- 下一 Sprint 的依赖已经准备好

## 5. Epic 总览

| Epic ID | 名称 | 对应目标 |
|---|---|---|
| E1 | 工程基线与开发环境 | 单仓、多应用、本地依赖、CI |
| E2 | 数据事实层与迁移 | P0 数据模型、seed、projection、outbox |
| E3 | 核心业务 API | 事件、证据、分支、操作、分析查询 |
| E4 | Workflow 与异步化 | Temporal、durable workflow、SSE |
| E5 | 分析引擎 P0 | 群体反应、定价状态、市场影响、建议 |
| E6 | 前端 MVP | 事件首页、工作台、审计页、操作页 |
| E7 | 权限、审计与治理 | OIDC、RBAC、审批、可观测性 |
| E8 | 测试、性能与验收 | 自动化测试、压测、staging、P0 验收 |

## 6. Sprint 1 Backlog

### Sprint Goal

建立可持续开发的单仓工程和本地开发环境。

### Stories

#### S1-1 单仓结构初始化

- Epic: `E1`
- Owner Lane: `Platform`
- Depends On: 无
- Output:
  - `apps/web`
  - `services/workflow-worker`
  - `packages/contracts`
  - `infra/docker`
  - 根级任务入口
- Tasks:
  - `T1-1-1` 新建目录骨架并补占位 README
  - `T1-1-2` 新建根目录 `.env.example`
  - `T1-1-3` 新建根目录 `.gitignore` 和 `.editorconfig`
  - `T1-1-4` 增加根级 `justfile` 或 `Taskfile.yml`
- Acceptance:
  - 仓库结构与技术方案一致
  - 不影响现有 `services/api` 启动

#### S1-2 本地依赖编排

- Epic: `E1`
- Owner Lane: `Platform`
- Depends On: `S1-1`
- Output:
  - 本地 `docker compose`
  - 统一依赖端口和环境变量
- Tasks:
  - `T1-2-1` 配置 `postgres`
  - `T1-2-2` 配置 `redis`
  - `T1-2-3` 配置 `temporal`
  - `T1-2-4` 配置 `temporal-ui`
  - `T1-2-5` 配置 `minio`
  - `T1-2-6` 固定网络、卷和启动顺序
- Acceptance:
  - 一条命令能拉起本地依赖
  - 启动后服务都可访问

#### S1-3 前端基础应用初始化

- Epic: `E1`
- Owner Lane: `FE`
- Depends On: `S1-1`
- Output:
  - `Next.js App Router` 基础项目
  - 前端目录规范
- Tasks:
  - `T1-3-1` 初始化 `apps/web`
  - `T1-3-2` 建立 `app/`、`components/`、`server/dal/`、`stores/`、`lib/`
  - `T1-3-3` 接入 `TanStack Query`
  - `T1-3-4` 接入 `Zustand`
  - `T1-3-5` 建立基础 layout、error、unauthorized 页面
- Acceptance:
  - 前端空项目可启动
  - 目录结构支持后续工作台页面开发

#### S1-4 合同生成链路

- Epic: `E1`
- Owner Lane: `BE-API`
- Depends On: `S1-1`
- Output:
  - OpenAPI 到前端类型的生成流程
- Tasks:
  - `T1-4-1` 固定 `openapi-v1-initial.yaml` 生成命令
  - `T1-4-2` 生成 TS types 到 `packages/contracts`
  - `T1-4-3` 生成轻量 client 或调用 wrapper
  - `T1-4-4` 在前端建立最小引用链路
- Acceptance:
  - 前端能 import 合同类型
  - 合同变更后可一键重生成

#### S1-5 基础质量门禁

- Epic: `E1`
- Owner Lane: `QA`
- Depends On: `S1-1`
- Output:
  - API/前端静态检查和最小 CI
- Tasks:
  - `T1-5-1` 为 API 接入 `pytest`
  - `T1-5-2` 为 API 接入 `ruff`
  - `T1-5-3` 为前端接入 `vitest` 或 `playwright`
  - `T1-5-4` 配置 CI 最小流水线
  - `T1-5-5` 增加 OpenAPI 合同检查任务
- Acceptance:
  - CI 至少能运行 lint、类型检查和最小测试

## 7. Sprint 2 Backlog

### Sprint Goal

完成 P0 数据事实层，为 API 和 workflow 提供稳定数据基座。

### Stories

#### S2-1 P0 数据模型冻结

- Epic: `E2`
- Owner Lane: `Data`
- Depends On: `S1-2`
- Output:
  - P0 最终表清单
  - schema 边界冻结
- Tasks:
  - `T2-1-1` 确认 `event_core / evidence / analysis / advice / audit / read_models`
  - `T2-1-2` 剔除 P1/P2 才需要的表
  - `T2-1-3` 固定 projection 和 outbox 必落范围
- Acceptance:
  - P0 表清单不再反复变动

#### S2-2 第二版 Alembic 迁移

- Epic: `E2`
- Owner Lane: `Data`
- Depends On: `S2-1`
- Output:
  - 第二版迁移文件
- Tasks:
  - `T2-2-1` 新建 `evidence_items`
  - `T2-2-2` 新建 `evidence_claims`
  - `T2-2-3` 新建 `evidence_claim_relations`
  - `T2-2-4` 新建 `baseline_context_snapshots`
  - `T2-2-5` 新建 `group_templates`
  - `T2-2-6` 新建 `group_state_snapshots`
  - `T2-2-7` 新建 `group_reactions`
  - `T2-2-8` 新建 `pricing_state_assessments`
  - `T2-2-9` 新建 `market_impacts`
  - `T2-2-10` 新建 `advice_cards`
  - `T2-2-11` 新建 `audit_logs`
  - `T2-2-12` 新建 `outbox_events`
  - `T2-2-13` 新建 `event_dashboard_projection`
  - `T2-2-14` 新建 `event_workbench_projection`
- Acceptance:
  - 空库可升级
  - 命名、schema、索引风格统一

#### S2-3 ORM 与仓储基础

- Epic: `E2`
- Owner Lane: `BE-API`
- Depends On: `S2-2`
- Output:
  - SQLAlchemy 模型
  - 仓储基础设施
- Tasks:
  - `T2-3-1` 为新增表补 ORM
  - `T2-3-2` 增加基础 repository 接口
  - `T2-3-3` 明确 append-only 表写入规则
  - `T2-3-4` 明确 projection 表刷新规则
- Acceptance:
  - ORM 与 Alembic 无漂移

#### S2-4 群体模板 Seed

- Epic: `E2`
- Owner Lane: `Data`
- Depends On: `S2-2`
- Output:
  - 8 类群体模板 seed
- Tasks:
  - `T2-4-1` 编写 seed 脚本
  - `T2-4-2` 定义模板最小字段
  - `T2-4-3` 处理幂等重复执行
- Acceptance:
  - 初始化后数据库中可查询 8 类标准群体

#### S2-5 数据库测试基线

- Epic: `E2`
- Owner Lane: `QA`
- Depends On: `S2-2`
- Output:
  - 数据库自动化测试
- Tasks:
  - `T2-5-1` 升级/回滚测试
  - `T2-5-2` 约束测试
  - `T2-5-3` 外键测试
  - `T2-5-4` seed 幂等测试
  - `T2-5-5` 索引存在性验证
- Acceptance:
  - 数据库变更具备最小回归保障

## 8. Sprint 3 Backlog

### Sprint Goal

让核心业务 API 脱离 placeholder，形成最小可用读写闭环。

### Stories

#### S3-1 应用层按领域拆分

- Epic: `E3`
- Owner Lane: `BE-API`
- Depends On: `S2-3`
- Output:
  - 领域化应用层
- Tasks:
  - `T3-1-1` 拆 `events/commands.py`
  - `T3-1-2` 拆 `events/queries.py`
  - `T3-1-3` 拆 `branches/commands.py`
  - `T3-1-4` 拆 `analysis/queries.py`
  - `T3-1-5` 拆 `advice/commands.py`
  - `T3-1-6` 拆 `operations/service.py`
- Acceptance:
  - 路由只保留参数解析和依赖注入

#### S3-2 事件创建与操作受理

- Epic: `E3`
- Owner Lane: `BE-API`
- Depends On: `S3-1`
- Output:
  - 真正的异步命令入口
- Tasks:
  - `T3-2-1` 重写 `POST /events`
  - `T3-2-2` 创建 `operation=accepted`
  - `T3-2-3` 生成 `workflow_id`
  - `T3-2-4` 保留 idempotency 语义
- Acceptance:
  - 同一 idempotency key 不会重复建事件

#### S3-3 事件查询接口

- Epic: `E3`
- Owner Lane: `BE-API`
- Depends On: `S3-1`
- Output:
  - 事件、版本、时间线、操作查询
- Tasks:
  - `T3-3-1` 实现 `GET /events`
  - `T3-3-2` 实现 `GET /events/{id}`
  - `T3-3-3` 实现 `GET /events/{id}/versions`
  - `T3-3-4` 实现 `GET /events/{id}/timeline`
  - `T3-3-5` 实现 `GET /operations/{id}`
- Acceptance:
  - 研究员可查询事件主档和操作状态

#### S3-4 证据接入

- Epic: `E3`
- Owner Lane: `BE-API`
- Depends On: `S2-2`
- Output:
  - 证据写入与事件绑定
- Tasks:
  - `T3-4-1` 实现 `POST /events/{id}/evidence`
  - `T3-4-2` 支持手工文本录入
  - `T3-4-3` 支持 URL/来源元数据录入
  - `T3-4-4` 落 `evidence_items`
  - `T3-4-5` 落 `evidence_claims`
  - `T3-4-6` 写 `audit_logs`
  - `T3-4-7` 写 `outbox_events`
- Acceptance:
  - `attachEvidence` 不再是未实现接口

#### S3-5 分支管理

- Epic: `E3`
- Owner Lane: `BE-API`
- Depends On: `S2-2`
- Output:
  - 分支列表、创建、编辑
- Tasks:
  - `T3-5-1` 实现 `GET /events/{id}/branches`
  - `T3-5-2` 实现 `POST /events/{id}/branches`
  - `T3-5-3` 实现 `PATCH /events/{id}/branches/{branch_id}`
  - `T3-5-4` 限制单主分支
  - `T3-5-5` 校验同事件父子关系
  - `T3-5-6` 概率范围校验
- Acceptance:
  - 不会产生双主分支和孤儿分支

#### S3-6 事件控制命令

- Epic: `E3`
- Owner Lane: `BE-API`
- Depends On: `S3-2`
- Output:
  - 重评估、冻结、恢复、取消
- Tasks:
  - `T3-6-1` 实现 `POST /events/{id}/re-evaluate`
  - `T3-6-2` 实现 `POST /events/{id}/freeze`
  - `T3-6-3` 实现 `POST /events/{id}/resume`
  - `T3-6-4` 实现 `POST /operations/{id}/cancel`
- Acceptance:
  - 状态迁移符合状态机规则

## 9. Sprint 4 Backlog

### Sprint Goal

把关键命令改造成 durable workflow，并打通 projection 与 SSE。

### Stories

#### S4-1 Workflow Worker 初始化

- Epic: `E4`
- Owner Lane: `BE-Workflow`
- Depends On: `S1-2`
- Output:
  - 可连接 Temporal 的 worker
- Tasks:
  - `T4-1-1` 初始化 `services/workflow-worker`
  - `T4-1-2` 接入 Temporal SDK
  - `T4-1-3` 固定 workflow id 规则
  - `T4-1-4` 固定 worker 启动参数
- Acceptance:
  - worker 可注册并执行空 workflow

#### S4-2 EventIntakeWorkflow

- Epic: `E4`
- Owner Lane: `BE-Workflow`
- Depends On: `S3-2`
- Output:
  - intake workflow
- Tasks:
  - `T4-2-1` 定义 workflow input/output
  - `T4-2-2` 生成初始版本
  - `T4-2-3` 初始化主分支和备选分支
  - `T4-2-4` 初始化 baseline
  - `T4-2-5` 更新 operation 状态
- Acceptance:
  - 创建事件后 workflow 能真实跑完

#### S4-3 EventReplayWorkflow

- Epic: `E4`
- Owner Lane: `BE-Workflow`
- Depends On: `S3-6`
- Output:
  - replay workflow
- Tasks:
  - `T4-3-1` 定义 replay 输入输出
  - `T4-3-2` 基于旧版本生成新版本
  - `T4-3-3` 重跑分析链路
  - `T4-3-4` 触发 projection 刷新
- Acceptance:
  - `re-evaluate` 会真实生成新版本

#### S4-4 EventLifecycleWorkflow

- Epic: `E4`
- Owner Lane: `BE-Workflow`
- Depends On: `S4-2`
- Output:
  - 长生命周期 workflow
- Tasks:
  - `T4-4-1` 实现 `add_evidence` signal
  - `T4-4-2` 实现 `freeze_event` signal
  - `T4-4-3` 实现 `resume_event` signal
  - `T4-4-4` 实现 `request_replay` signal
  - `T4-4-5` 实现状态 query
- Acceptance:
  - 事件进入长期 workflow 管理

#### S4-5 Outbox、Projection、SSE

- Epic: `E4`
- Owner Lane: `BE-Workflow`
- Depends On: `S2-2`
- Output:
  - outbox consumer
  - projection updater
  - SSE publisher
- Tasks:
  - `T4-5-1` 实现 outbox 消费器
  - `T4-5-2` 刷新 dashboard projection
  - `T4-5-3` 刷新 workbench projection
  - `T4-5-4` 对接 `/stream/events/{event_id}`
  - `T4-5-5` 对接 `/stream/operations/{operation_id}`
- Acceptance:
  - `dashboard/workbench` 已改读 projection
  - SSE 不再是静态示例

## 10. Sprint 5 Backlog

### Sprint Goal

让系统产出真实的多群体分析结果。

### Stories

#### S5-1 群体模板执行化

- Epic: `E5`
- Owner Lane: `Data`
- Depends On: `S2-4`
- Output:
  - 模板版本机制
  - 可执行群体参数
- Tasks:
  - `T5-1-1` 固定模板字段
  - `T5-1-2` 增加模板版本
  - `T5-1-3` 区分模板与快照
- Acceptance:
  - 后续分析使用快照而不是直接读模板

#### S5-2 GroupStateSnapshot

- Epic: `E5`
- Owner Lane: `Data`
- Depends On: `S5-1`
- Output:
  - 群体状态快照
- Tasks:
  - `T5-2-1` 设计快照输入
  - `T5-2-2` 输出当前姿态
  - `T5-2-3` 输出拥挤度判断
  - `T5-2-4` 输出被迫交易概率
  - `T5-2-5` 输出约束和反应窗口
- Acceptance:
  - 同一群体在不同版本中可产生不同状态

#### S5-3 GroupReactionActivity

- Epic: `E5`
- Owner Lane: `BE-Workflow`
- Depends On: `S5-2`
- Output:
  - 结构化群体反应
- Tasks:
  - `T5-3-1` 固定 reaction schema
  - `T5-3-2` 实现结构化输出
  - `T5-3-3` 落库到 `group_reactions`
  - `T5-3-4` 对接查询接口
- Acceptance:
  - `group-reactions` 返回真实矩阵数据

#### S5-4 定价状态与市场影响

- Epic: `E5`
- Owner Lane: `BE-Workflow`
- Depends On: `S5-3`
- Output:
  - 定价状态
  - 资产层市场影响
- Tasks:
  - `T5-4-1` 实现四档定价状态
  - `T5-4-2` 实现五类资产映射
  - `T5-4-3` 落库到 `pricing_state_assessments`
  - `T5-4-4` 落库到 `market_impacts`
- Acceptance:
  - `pricing-state` 和 `market-impacts` 返回真实数据

#### S5-5 Advice Drafts

- Epic: `E5`
- Owner Lane: `BE-Workflow`
- Depends On: `S5-4`
- Output:
  - 建议卡草稿
- Tasks:
  - `T5-5-1` 固定建议类型枚举
  - `T5-5-2` 实现 trade/hedge/wait/abstain 四类输出
  - `T5-5-3` 增加触发条件和失效条件
  - `T5-5-4` 增加主要风险和置信度
  - `T5-5-5` 落库到 `advice_cards`
- Acceptance:
  - `advice` 不再返回空集
  - 允许观望和弃权

## 11. Sprint 6 Backlog

### Sprint Goal

交付首个可演示的前端工作台。

### Stories

#### S6-1 页面路由与布局

- Epic: `E6`
- Owner Lane: `FE`
- Depends On: `S1-3`
- Output:
  - 页面路由骨架
- Tasks:
  - `T6-1-1` 新建 `/events`
  - `T6-1-2` 新建 `/events/[eventId]`
  - `T6-1-3` 新建 `/events/[eventId]/workbench`
  - `T6-1-4` 新建 `/events/[eventId]/audit`
  - `T6-1-5` 新建 `/audit/operations/[operationId]`
- Acceptance:
  - 所有关键页面可访问

#### S6-2 Server DAL

- Epic: `E6`
- Owner Lane: `FE`
- Depends On: `S4-5`
- Output:
  - 安全 DAL 层
- Tasks:
  - `T6-2-1` 实现 `getEventsList`
  - `T6-2-2` 实现 `getEventDashboard`
  - `T6-2-3` 实现 `getEventWorkbench`
  - `T6-2-4` 实现 `getEventAudit`
  - `T6-2-5` 实现 `getOperationDetail`
- Acceptance:
  - Server Components 不经由 Route Handler 获取主数据

#### S6-3 Dashboard 页面

- Epic: `E6`
- Owner Lane: `FE`
- Depends On: `S6-2`
- Output:
  - 事件列表页
  - 事件首页
- Tasks:
  - `T6-3-1` 实现事件列表
  - `T6-3-2` 实现状态筛选
  - `T6-3-3` 实现事件搜索
  - `T6-3-4` 实现主分支卡
  - `T6-3-5` 实现基线摘要
  - `T6-3-6` 实现最新变更摘要
- Acceptance:
  - 首页完全基于 dashboard projection

#### S6-4 Workbench 页面

- Epic: `E6`
- Owner Lane: `FE`
- Depends On: `S5-5`
- Output:
  - 工作台 MVP
- Tasks:
  - `T6-4-1` 实现 `BranchTreeClient`
  - `T6-4-2` 实现 `GroupReactionMatrixClient`
  - `T6-4-3` 实现 `PricingStateCardClient`
  - `T6-4-4` 实现 `MarketHeatmapClient`
  - `T6-4-5` 实现 `AdviceDrawerClient`
- Acceptance:
  - 用户可查看完整 workbench 摘要

#### S6-5 审计页与操作页

- Epic: `E6`
- Owner Lane: `FE`
- Depends On: `S3-3`
- Output:
  - 审计页
  - 操作页
- Tasks:
  - `T6-5-1` 实现版本列表
  - `T6-5-2` 实现状态迁移视图
  - `T6-5-3` 实现操作状态和进度展示
  - `T6-5-4` 实现失败原因展示
- Acceptance:
  - 用户可追踪一次分析操作和事件演进

#### S6-6 SSE 前端接入

- Epic: `E6`
- Owner Lane: `FE`
- Depends On: `S4-5`
- Output:
  - SSE 驱动前端刷新
- Tasks:
  - `T6-6-1` 接事件流
  - `T6-6-2` 接操作流
  - `T6-6-3` 固定 query invalidation 规则
  - `T6-6-4` 增加 operation store 更新逻辑
- Acceptance:
  - 前端无需刷新页面即可看到关键更新

## 12. Sprint 7 Backlog

### Sprint Goal

补齐权限、审计、审批和可观测性。

### Stories

#### S7-1 OIDC 集成

- Epic: `E7`
- Owner Lane: `Platform`
- Depends On: `S6-2`
- Output:
  - 替换当前 stub principal
- Tasks:
  - `T7-1-1` 接统一身份源
  - `T7-1-2` 建立会话解析
  - `T7-1-3` 输出 `user_id / workspace_id / roles`
- Acceptance:
  - 后端不再依赖 stub principal

#### S7-2 RBAC 与属性约束

- Epic: `E7`
- Owner Lane: `BE-API`
- Depends On: `S7-1`
- Output:
  - 角色与资源边界
- Tasks:
  - `T7-2-1` 固定角色矩阵
  - `T7-2-2` 实现 workspace 强校验
  - `T7-2-3` 限制 Advice 审批权限
  - `T7-2-4` 限制审计查看权限
- Acceptance:
  - 越权访问和越权审批都会被拒绝

#### S7-3 Advice 审批流

- Epic: `E7`
- Owner Lane: `BE-API`
- Depends On: `S5-5`
- Output:
  - 审批与拒绝闭环
- Tasks:
  - `T7-3-1` 实现 `approveAdvice`
  - `T7-3-2` 实现 `rejectAdvice`
  - `T7-3-3` 写审计日志
  - `T7-3-4` 发 outbox 事件
- Acceptance:
  - 建议卡有完整审批状态流转

#### S7-4 审计与可观测性

- Epic: `E7`
- Owner Lane: `Platform`
- Depends On: `S4-5`
- Output:
  - 审计闭环
  - OTel 接入
- Tasks:
  - `T7-4-1` 补关键命令审计
  - `T7-4-2` 接 API trace
  - `T7-4-3` 接 workflow trace
  - `T7-4-4` 接 consumer trace
  - `T7-4-5` 接前端基础埋点
- Acceptance:
  - 关键路径可追踪、可审计

## 13. Sprint 8 Backlog

### Sprint Goal

完成 P0 自动化测试、staging 联调和验收发布准备。

### Stories

#### S8-1 数据库和 API 测试补齐

- Epic: `E8`
- Owner Lane: `QA`
- Depends On: `S3-6`
- Output:
  - 数据库/API 测试矩阵
- Tasks:
  - `T8-1-1` 迁移升级回滚测试
  - `T8-1-2` 合同测试
  - `T8-1-3` 权限测试
  - `T8-1-4` 幂等测试
  - `T8-1-5` 分页测试
  - `T8-1-6` 状态机测试
- Acceptance:
  - 关键 API 行为具备自动化覆盖

#### S8-2 Workflow 测试补齐

- Epic: `E8`
- Owner Lane: `QA`
- Depends On: `S4-4`
- Output:
  - workflow 自动化测试
- Tasks:
  - `T8-2-1` workflow unit test
  - `T8-2-2` activity unit test
  - `T8-2-3` replay test
  - `T8-2-4` signal/query/update test
- Acceptance:
  - workflow 变更可被 replay 测试保护

#### S8-3 前端测试补齐

- Epic: `E8`
- Owner Lane: `QA`
- Depends On: `S6-6`
- Output:
  - 前端集成测试
- Tasks:
  - `T8-3-1` 路由权限测试
  - `T8-3-2` DAL 安全测试
  - `T8-3-3` query invalidation 测试
  - `T8-3-4` SSE 集成测试
- Acceptance:
  - 前端关键交互具备回归保障

#### S8-4 staging 联调与验收

- Epic: `E8`
- Owner Lane: `Platform`
- Depends On: `S8-1`, `S8-2`, `S8-3`
- Output:
  - staging 验收报告
- Tasks:
  - `T8-4-1` 部署 staging
  - `T8-4-2` 跑端到端演示脚本
  - `T8-4-3` 汇总已完成能力
  - `T8-4-4` 汇总未完成项和已知风险
  - `T8-4-5` 产出 P1 backlog
- Acceptance:
  - staging 可完成完整演示链路

## 14. 关键依赖图

- `Sprint 1` 是所有后续 Sprint 的基础
- `Sprint 2` 完成前，不应大规模推进 `Sprint 3+`
- `Sprint 4` 的 projection/outbox 未完成前，前端工作台只能做骨架，不应做深度联调
- `Sprint 5` 未完成前，工作台只能展示空视图或 mock，不应宣称 P0 可演示
- `Sprint 7` 未完成前，不应做正式试点演示
- `Sprint 8` 未完成前，不应将 P0 视为可交付版本

## 15. 建议映射到 Jira 的 Issue 层级

建议映射如下：

- `Epic`
  - `E1` 到 `E8`
- `Story`
  - `S1-1` 到 `S8-4`
- `Sub-task`
  - `T1-1-1` 到 `T8-4-5`

建议命名格式：

- Epic: `E4 Workflow 与异步化`
- Story: `S4-2 EventIntakeWorkflow`
- Task: `T4-2-3 初始化主分支和备选分支`

## 16. P0 范围外事项

以下事项不进入当前 backlog：

- 历史事件学习框架
- 跨事件不变量发现
- 深度反事实实验
- 复杂供应链图谱
- 图数据库和时序数据库的强依赖接入
- 自动参数校准和偏差学习

这些统一留到 P1/P2。
