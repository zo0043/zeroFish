# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> 实现规格说明  
> 版本：v1.0  
> 日期：2026-03-17

## 1. 目的

这份文档继续细化：

- [solution-architecture.md](/home/zo0043/github/zeroFish/solution-architecture.md)
- [frontend-backend-technical-solution.md](/home/zo0043/github/zeroFish/frontend-backend-technical-solution.md)

目标不是重复技术选型，而是把它推进到可实施规格：

- 核心领域对象
- PostgreSQL 表设计
- 读写模型
- OpenAPI 契约
- Temporal workflow 规格
- 前端 route、DAL、组件和 query key 规格
- 事件流、缓存失效和权限边界

## 2. 关键实现约束

### 2.1 系统事实源

以下对象必须以 PostgreSQL 为事实源：

- 事件主档
- 事件状态流转
- 事件版本
- 分支树
- 群体状态快照
- 群体反应快照
- 建议卡
- 人工复核记录
- 审计日志索引
- 异步操作记录

### 2.2 只读投影

以下页面禁止在请求期直接跨 10+ 张业务表动态聚合：

- 事件首页
- 推演工作台
- 组合风险台
- 审计回放首页

这些页面必须依赖 projection/read model。

### 2.3 Workflow 边界

所有满足以下特征的任务都必须走 Temporal：

- 超过单次 HTTP 生命周期
- 需要重试
- 需要人工信号
- 需要回放
- 需要版本兼容
- 需要串联多个 Activity

## 3. 统一标识与时间约定

### 3.1 ID 规则

- 主键：`uuid`
- 对外暴露 ID：同样使用 `uuid`
- 工作流 ID：可读业务前缀 + `uuid`
- SSE event id：单调递增 snowflake 或数据库序列号

### 3.2 时间规则

- 所有持久化时间：UTC
- API 返回时间：RFC3339 UTC
- 前端按用户时区显示

### 3.3 删除规则

P0 阶段默认不做硬删除。

采用：

- `deleted_at`
- `archived_at`
- `is_active`

审计和版本记录一律 append-only。

## 4. 领域对象规格

## 4.1 Event

表示一个逻辑主事件。

核心字段：

```ts
type Event = {
  id: string
  workspaceId: string
  title: string
  slug: string
  kind: 'policy' | 'geopolitical' | 'composite'
  status:
    | 'detected'
    | 'triaged'
    | 'active'
    | 'monitoring'
    | 'replay_required'
    | 'frozen'
    | 'archived'
  severity: 'low' | 'medium' | 'high' | 'critical'
  uncertaintyLevel: 'low' | 'medium' | 'high'
  startedAt: string | null
  primaryRegion: string | null
  primaryAssetClass: string | null
  latestVersionId: string | null
  currentBaselineSnapshotId: string | null
  currentPrimaryBranchId: string | null
  createdBy: string
  createdAt: string
  updatedAt: string
}
```

约束：

- `slug` 在 `workspace_id` 内唯一
- `status` 只能通过状态机迁移
- `latest_version_id` 必须指向同一 `event_id`

## 4.2 EventStateTransition

记录事件状态迁移。

核心字段：

```ts
type EventStateTransition = {
  id: string
  eventId: string
  fromStatus: Event['status'] | null
  toStatus: Event['status']
  reasonCode:
    | 'initial_triage'
    | 'new_evidence'
    | 'manual_freeze'
    | 'replay_triggered'
    | 'resolved'
    | 'archived'
  reasonText: string | null
  actorType: 'system' | 'user' | 'workflow'
  actorId: string | null
  createdAt: string
}
```

## 4.3 EventVersion

事件分析版本快照。

说明：

- 每次关键重评估、实验分叉、人工 override 都产生新版本
- 首页默认展示 latest published version

核心字段：

```ts
type EventVersion = {
  id: string
  eventId: string
  versionNo: number
  sourceType: 'system' | 'manual_override' | 'experiment'
  basedOnVersionId: string | null
  summary: string | null
  changeSummary: string | null
  createdBy: string | null
  createdAt: string
}
```

唯一约束：

- `(event_id, version_no)`

## 4.4 Evidence

原始证据对象。

核心字段：

```ts
type Evidence = {
  id: string
  workspaceId: string
  sourceType:
    | 'official'
    | 'news'
    | 'social'
    | 'market_tick'
    | 'research'
    | 'manual_input'
  sourceName: string
  externalId: string | null
  sourceUrl: string | null
  title: string | null
  contentHash: string
  language: string | null
  publishedAt: string | null
  ingestedAt: string
  credibilityScore: number
  freshnessScore: number
  riskFlag: 'normal' | 'high_noise' | 'restricted'
  objectPath: string | null
}
```

索引建议：

- `(workspace_id, source_type, published_at desc)`
- `content_hash`
- `external_id`

## 4.5 EvidenceClaim

对原始证据提取后的结构化断言。

这是证据治理的核心，而不是附属表。

核心字段：

```ts
type EvidenceClaim = {
  id: string
  evidenceId: string
  eventId: string | null
  claimType:
    | 'supporting'
    | 'counter'
    | 'unverified'
    | 'retracted'
    | 'contextual'
  subjectType:
    | 'event'
    | 'actor'
    | 'asset'
    | 'narrative'
    | 'supply_chain'
  subjectKey: string
  claimText: string
  confidence: number
  extractedBy: 'system' | 'analyst'
  createdAt: string
}
```

辅助关系表：

- `evidence_claim_relations`
  - `source_claim_id`
  - `target_claim_id`
  - `relation_type` = `supports | contradicts | supersedes | duplicates`

## 4.6 BaselineContextSnapshot

事件触发时的市场基线。

核心字段：

```ts
type BaselineContextSnapshot = {
  id: string
  eventId: string
  eventVersionId: string
  macroRegime:
    | 'disinflation'
    | 'stagflation_risk'
    | 'growth_scare'
    | 'policy_easing'
    | 'policy_tightening'
    | 'unknown'
  expectationGap: number | null
  crowdingScore: number | null
  liquidityScore: number | null
  valuationScore: number | null
  pricingStateHint:
    | 'unpriced'
    | 'partially_priced'
    | 'priced'
    | 'overpriced'
    | 'unknown'
  notes: string | null
  snapshotAt: string
}
```

## 4.7 ScenarioBranch

事件分支树节点。

核心字段：

```ts
type ScenarioBranch = {
  id: string
  eventId: string
  parentBranchId: string | null
  branchKind:
    | 'base'
    | 'escalation'
    | 'deescalation'
    | 'delayed'
    | 'secondary_shock'
    | 'tail'
  name: string
  description: string | null
  branchDepth: number
  isPrimary: boolean
  isActive: boolean
  triggerConditions: unknown
  invalidationConditions: unknown
  timeWindow: unknown
  createdAt: string
  updatedAt: string
}
```

约束：

- 同一 `event_id` 只能有一个 `isPrimary = true`
- `branch_depth` 根节点为 `0`

## 4.8 BranchProbabilitySnapshot

记录每次分支概率更新。

核心字段：

```ts
type BranchProbabilitySnapshot = {
  id: string
  eventId: string
  branchId: string
  eventVersionId: string
  probability: number
  confidence: number
  rationale: string | null
  updatedBy: 'system' | 'analyst'
  createdAt: string
}
```

约束：

- `probability` 在 `[0, 1]`
- 同一 `event_version_id` 下所有顶层分支概率和应接近 `1`

## 4.9 ActorProfile

用于统一政策和地缘行动体。

核心字段：

```ts
type ActorProfile = {
  id: string
  eventId: string
  actorType:
    | 'central_bank'
    | 'government'
    | 'regulator'
    | 'military_actor'
    | 'proxy_actor'
    | 'corporate'
  name: string
  intentSummary: string | null
  capabilitySummary: string | null
  constraintsSummary: string | null
  redLines: unknown
  reversibility: 'reversible' | 'partially_reversible' | 'irreversible' | 'unknown'
  createdAt: string
}
```

## 4.10 GroupTemplate

8 类群体的静态模板。

核心字段：

```ts
type GroupTemplate = {
  id: string
  code:
    | 'policy_regulator'
    | 'macro_fund'
    | 'long_only'
    | 'cta_trend'
    | 'market_maker'
    | 'corp_hedger'
    | 'media_sellside'
    | 'retail_sentiment'
  name: string
  objectiveFunction: string
  riskPreference: string
  informationAccess: string
  reactionLagRule: string
  executionConstraints: string
  commonFailureModes: string
  amplificationRole: string
  isActive: boolean
}
```

## 4.11 GroupStateSnapshot

群体当前状态，而不是永远只看模板。

核心字段：

```ts
type GroupStateSnapshot = {
  id: string
  eventId: string
  eventVersionId: string
  groupTemplateId: string
  stateLabel: string
  positioningScore: number | null
  stressScore: number | null
  forcedActionProbability: number | null
  watchfulnessScore: number | null
  notes: string | null
  snapshotAt: string
}
```

## 4.12 GroupReaction

一次版本、一个分支、一个群体的反应结果。

核心字段：

```ts
type GroupReaction = {
  id: string
  eventId: string
  eventVersionId: string
  branchId: string
  groupTemplateId: string
  groupStateSnapshotId: string
  stance:
    | 'risk_on'
    | 'risk_off'
    | 'neutral'
    | 'buy_hedge'
    | 'reduce_exposure'
    | 'wait'
  reactionWindow: 'T1D' | 'T3D' | 'T2W' | 'T1M'
  confidence: number
  expectedActions: unknown
  impactSummary: string | null
  evidenceSummary: string | null
  createdAt: string
}
```

唯一约束：

- `(event_version_id, branch_id, group_template_id, reaction_window)`

## 4.13 NarrativeCluster

叙事聚类结果。

核心字段：

```ts
type NarrativeCluster = {
  id: string
  eventId: string
  eventVersionId: string
  label: string
  clusterKind: 'fact' | 'narrative' | 'counter_narrative'
  prominenceScore: number
  velocityScore: number
  sourceDiversityScore: number
  riskFlag: 'normal' | 'high_noise'
  createdAt: string
}
```

## 4.14 PricingStateAssessment

定价状态判断结果。

核心字段：

```ts
type PricingStateAssessment = {
  id: string
  eventId: string
  eventVersionId: string
  branchId: string
  state: 'unpriced' | 'partially_priced' | 'priced' | 'overpriced'
  squeezeRiskScore: number | null
  volatilityShockScore: number | null
  liquidityFragilityScore: number | null
  stopOutRiskScore: number | null
  rationale: string | null
  createdAt: string
}
```

## 4.15 MarketImpact

资产影响快照。

核心字段：

```ts
type MarketImpact = {
  id: string
  eventId: string
  eventVersionId: string
  branchId: string
  assetClass:
    | 'rates'
    | 'fx'
    | 'equity'
    | 'commodity'
    | 'gold'
    | 'credit'
    | 'regional_risk_asset'
  assetKey: string
  horizon: 'T1D' | 'T3D' | 'T2W' | 'T1M'
  priceDirection: 'up' | 'down' | 'flat' | 'uncertain'
  volatilityDirection: 'up' | 'down' | 'flat' | 'uncertain'
  liquidityDirection: 'better' | 'worse' | 'flat' | 'uncertain'
  correlationShift: string | null
  heatScore: number | null
  createdAt: string
}
```

## 4.16 AdviceCard

最终建议输出对象。

核心字段：

```ts
type AdviceCard = {
  id: string
  eventId: string
  eventVersionId: string
  branchId: string | null
  outputMode: 'research' | 'investment_committee' | 'risk_control'
  adviceType: 'opportunity' | 'defense' | 'watch' | 'abstain'
  title: string
  thesis: string
  timeWindow: 'T1D' | 'T3D' | 'T2W' | 'T1M'
  triggerConditions: unknown
  exitConditions: unknown
  invalidationConditions: unknown
  majorRisks: unknown
  confidence: number
  reviewStatus: 'draft' | 'review_required' | 'approved' | 'rejected'
  reviewedBy: string | null
  reviewedAt: string | null
  createdAt: string
}
```

## 4.17 Operation

统一长任务状态对象。

核心字段：

```ts
type Operation = {
  id: string
  workspaceId: string
  kind:
    | 'event_create'
    | 'event_replay'
    | 'experiment_run'
    | 'projection_refresh'
  targetType: 'event' | 'experiment' | 'portfolio'
  targetId: string
  workflowId: string | null
  status: 'accepted' | 'running' | 'succeeded' | 'failed' | 'cancelled'
  stage: string | null
  progress: number | null
  errorCode: string | null
  errorMessage: string | null
  requestedBy: string
  createdAt: string
  updatedAt: string
}
```

## 5. PostgreSQL 表设计

## 5.1 核心表清单

推荐 schema：

- `identity.users`
- `identity.roles`
- `identity.user_role_bindings`
- `event_core.events`
- `event_core.event_state_transitions`
- `event_core.event_versions`
- `evidence.evidence_items`
- `evidence.evidence_claims`
- `evidence.evidence_claim_relations`
- `analysis.baseline_context_snapshots`
- `scenario.scenario_branches`
- `scenario.branch_probability_snapshots`
- `analysis.actor_profiles`
- `analysis.group_templates`
- `analysis.group_state_snapshots`
- `analysis.group_reactions`
- `analysis.narrative_clusters`
- `analysis.pricing_state_assessments`
- `analysis.market_impacts`
- `advice.advice_cards`
- `analysis.portfolio_impacts`
- `audit.operations`
- `audit.audit_logs`
- `audit.outbox_events`
- `read_models.event_dashboard_projection`
- `read_models.event_workbench_projection`
- `read_models.portfolio_risk_projection`

## 5.2 建表原则

- 主事实表尽量 typed columns + 少量 `jsonb`
- 过滤/排序字段不要只存在于 `jsonb`
- projection 表允许宽表
- 所有表带：
  - `id`
  - `created_at`
  - `updated_at`
  - `workspace_id`，如果是租户级数据

## 5.3 索引策略

### 5.3.1 events

- `idx_events_workspace_status_updated_at`
- `idx_events_workspace_kind_started_at`
- `uq_events_workspace_slug`

### 5.3.2 evidence_items

- `idx_evidence_workspace_source_published_at`
- `idx_evidence_content_hash`
- `idx_evidence_external_id`

### 5.3.3 event_versions

- `uq_event_versions_event_version_no`
- `idx_event_versions_event_created_at_desc`

### 5.3.4 scenario_branches

- `idx_branches_event_parent`
- `idx_branches_event_primary`

### 5.3.5 group_reactions

- `uq_group_reactions_version_branch_group_window`
- `idx_group_reactions_event_version`

### 5.3.6 advice_cards

- `idx_advice_event_version_mode`
- `idx_advice_review_status_created_at`

### 5.3.7 operations

- `idx_operations_target`
- `idx_operations_status_created_at`
- `uq_operations_idempotency_key`

## 5.4 表分区建议

建议从 P1 开始对以下表按月分区：

- `audit.audit_logs`
- `evidence.evidence_items`
- `analysis.market_impacts`
- `audit.outbox_events`

## 5.5 Projection 设计

### 5.5.1 event_dashboard_projection

服务于事件首页。

字段应直接包含：

- `event_id`
- `event_title`
- `event_status`
- `latest_version_no`
- `primary_branch_id`
- `primary_branch_name`
- `primary_branch_probability`
- `uncertainty_level`
- `baseline_summary`
- `top_evidence_summary`
- `latest_change_summary`
- `updated_at`

### 5.5.2 event_workbench_projection

服务于推演工作台。

字段应聚合：

- 分支树摘要
- 群体反应矩阵摘要
- 定价状态摘要
- 热力图摘要
- 最新建议摘要

结构可以使用 `jsonb` 宽表，但投影更新必须由 outbox 驱动。

## 5.6 Outbox 模式

每次业务事务提交时同步写入 `audit.outbox_events`。

事件类型示例：

- `event.created`
- `event.version.created`
- `event.state.changed`
- `branch.probability.updated`
- `group.reaction.created`
- `pricing.assessment.created`
- `advice.review_status.changed`

消费端：

- projection updater
- SSE publisher
- evaluator ingest

## 6. OpenAPI 契约规格

## 6.1 资源分类

### 查询类

- `GET /api/v1/events`
- `GET /api/v1/events/{event_id}`
- `GET /api/v1/events/{event_id}/dashboard`
- `GET /api/v1/events/{event_id}/workbench`
- `GET /api/v1/events/{event_id}/timeline`
- `GET /api/v1/events/{event_id}/versions`
- `GET /api/v1/events/{event_id}/branches`
- `GET /api/v1/events/{event_id}/group-reactions`
- `GET /api/v1/events/{event_id}/pricing-state`
- `GET /api/v1/events/{event_id}/market-impacts`
- `GET /api/v1/events/{event_id}/advice`
- `GET /api/v1/events/{event_id}/audit`
- `GET /api/v1/operations/{operation_id}`
- `GET /api/v1/portfolios/{portfolio_id}/event-impacts`

### 命令类

- `POST /api/v1/events`
- `POST /api/v1/events/{event_id}/evidence`
- `POST /api/v1/events/{event_id}/re-evaluate`
- `POST /api/v1/events/{event_id}/freeze`
- `POST /api/v1/events/{event_id}/resume`
- `POST /api/v1/events/{event_id}/branches`
- `PATCH /api/v1/events/{event_id}/branches/{branch_id}`
- `POST /api/v1/events/{event_id}/experiments`
- `POST /api/v1/advice/{advice_id}/approve`
- `POST /api/v1/advice/{advice_id}/reject`
- `POST /api/v1/operations/{operation_id}/cancel`

## 6.2 Dashboard DTO

```ts
type EventDashboardDTO = {
  event: {
    id: string
    title: string
    status: string
    kind: string
    severity: string
    updatedAt: string
  }
  baseline: {
    macroRegime: string | null
    expectationGap: number | null
    crowdingScore: number | null
    liquidityScore: number | null
    pricingStateHint: string | null
  }
  primaryBranch: {
    id: string | null
    name: string | null
    probability: number | null
    confidence: number | null
  }
  topEvidence: Array<{
    id: string
    sourceType: string
    title: string | null
    publishedAt: string | null
    credibilityScore: number
  }>
  lastChangeSummary: string | null
}
```

## 6.3 Workbench DTO

```ts
type EventWorkbenchDTO = {
  eventId: string
  versionId: string
  branchTree: unknown
  groupMatrix: Array<{
    groupCode: string
    groupState: string | null
    T1D: string | null
    T3D: string | null
    T2W: string | null
    T1M: string | null
  }>
  pricingState: {
    state: string
    squeezeRiskScore: number | null
    liquidityFragilityScore: number | null
  } | null
  heatmap: Array<{
    assetKey: string
    horizon: string
    heatScore: number | null
    priceDirection: string
  }>
  adviceSummary: Array<{
    id: string
    type: string
    title: string
    confidence: number
    reviewStatus: string
  }>
}
```

## 6.4 Command 语义

### 6.4.1 创建事件

`POST /api/v1/events`

请求：

```json
{
  "title": "Strait of Hormuz disruption risk",
  "kind": "geopolitical",
  "initial_evidence_ids": ["evi_1", "evi_2"],
  "manual_hypothesis": "shipping disruption could tighten oil supply"
}
```

响应：

```json
{
  "event_id": "evt_123",
  "operation_id": "op_123",
  "status": "accepted"
}
```

### 6.4.2 重评估

`POST /api/v1/events/{event_id}/re-evaluate`

请求：

```json
{
  "reason_code": "new_evidence",
  "evidence_ids": ["evi_99"],
  "force_rebuild_baseline": false
}
```

### 6.4.3 建议审批

`POST /api/v1/advice/{advice_id}/approve`

请求：

```json
{
  "comment": "logic and evidence checked",
  "output_mode": "risk_control"
}
```

## 6.5 幂等性规则

以下命令必须要求 `Idempotency-Key`：

- 创建事件
- 添加证据
- 重评估
- 创建实验
- 审批/驳回建议

幂等键保存期建议：

- `24h` 到 `72h`

## 7. Temporal Workflow 规格

## 7.1 Workflow 清单

### 7.1.1 EventIntakeWorkflow

职责：

- 接收初始证据
- 去重
- 建立事件主档
- 生成 v1 版本
- 初始化主分支和备选分支
- 启动首次分析

输入：

```ts
type EventIntakeInput = {
  workspaceId: string
  title: string
  kind: 'policy' | 'geopolitical' | 'composite'
  initialEvidenceIds: string[]
  initiatedBy: string
}
```

输出：

- `event_id`
- `event_version_id`
- `operation_id`

### 7.1.2 EventLifecycleWorkflow

长生命周期 workflow。

职责：

- 响应新证据
- 更新状态
- 触发重评估
- 等待人工复核
- 周期性继续跟踪

建议：

- 每个 `event_id` 一个主 lifecycle workflow
- workflow history 达到阈值后 `continue-as-new`

### 7.1.3 EventReplayWorkflow

职责：

- 基于指定事件版本重跑分析
- 用于增量证据和人工触发重评估

### 7.1.4 ExperimentWorkflow

职责：

- 基于事件版本 fork 出实验版本
- 覆盖分支概率、行动体参数、群体状态假设
- 输出对比结果

### 7.1.5 ProjectionRefreshWorkflow

职责：

- 异步刷新 dashboard/workbench/portfolio projection

## 7.2 Workflow/Activity 约束

Workflow 代码中禁止：

- 网络请求
- 数据库读写
- LLM 调用
- 文件系统副作用
- 非确定性系统时间使用

这些都必须放在 Activity。

## 7.3 EventLifecycleWorkflow Signals

- `add_evidence(evidence_ids: string[])`
- `freeze_event(reason: string)`
- `resume_event(reason: string)`
- `request_replay(reason_code: string)`
- `attach_manual_note(note_id: string)`
- `cancel_requested()`

## 7.4 EventLifecycleWorkflow Queries

- `get_current_stage()`
- `get_current_status()`
- `get_latest_version_id()`
- `get_latest_operation_id()`

## 7.5 EventLifecycleWorkflow Updates

用于需要强一致反馈的变更：

- `set_priority(level)`
- `request_manual_review(output_mode)`

## 7.6 Activity 清单

- `NormalizeEvidenceActivity`
- `LinkEvidenceToEventActivity`
- `SnapshotBaselineContextActivity`
- `BuildScenarioTreeActivity`
- `RunActorAssessmentActivity`
- `SnapshotGroupStatesActivity`
- `RunGroupReactionActivity`
- `RunNarrativeClusteringActivity`
- `RunPricingAssessmentActivity`
- `RunMarketImpactMappingActivity`
- `RunPortfolioImpactMappingActivity`
- `GenerateAdviceDraftsActivity`
- `PersistAnalysisVersionActivity`
- `WriteOutboxEventsActivity`
- `RefreshDashboardProjectionActivity`
- `RefreshWorkbenchProjectionActivity`

## 7.7 重试策略

建议默认 Activity policy：

- 初始间隔：`2s`
- backoff：`2.0`
- 最大间隔：`1m`
- 最大尝试：`5`

对以下 Activity 单独配置：

- LLM 调用：更短超时，更少重试
- 外部新闻拉取：中等重试
- projection 更新：可高重试

## 8. 前端实现规格

## 8.1 Route 结构

```text
/events
/events/[eventId]
/events/[eventId]/workbench
/events/[eventId]/timeline
/events/[eventId]/advice
/events/[eventId]/audit
/events/[eventId]/experiments/new
/experiments/[experimentId]
/portfolio/[portfolioId]/event-impacts
/audit/operations/[operationId]
```

## 8.2 页面职责

### `/events/[eventId]`

Server Component：

- 拉取 `EventDashboardDTO`
- 做权限校验
- 决定用户可见模块

Client Components：

- evidence ticker
- small probability chart

### `/events/[eventId]/workbench`

Server Component：

- 拉取 `EventWorkbenchDTO`
- 注入 dehydrated query state

Client Components：

- branch tree editor
- group matrix grid
- pricing state card
- heatmap panel
- advice drawer

### `/events/[eventId]/audit`

Server Component：

- 拉取版本列表和最新回放摘要

Client Components：

- version diff viewer
- replay scrubber

## 8.3 前端 DAL 规格

建议文件：

- `server/dal/events/get-event-dashboard.ts`
- `server/dal/events/get-event-workbench.ts`
- `server/dal/events/get-event-audit.ts`
- `server/dal/portfolio/get-portfolio-impact.ts`

每个 DAL 函数必须：

- 调用 `verifySession()`
- 检查 `workspace_id`
- 裁剪为 DTO
- 标记 cache policy

## 8.4 Query Key 规格

统一 key：

- `['event', eventId, 'dashboard']`
- `['event', eventId, 'workbench', versionId]`
- `['event', eventId, 'timeline']`
- `['event', eventId, 'advice', outputMode]`
- `['operation', operationId]`
- `['portfolio', portfolioId, 'event-impact', eventId]`

## 8.5 SSE 协议

频道：

- `/api/v1/stream/events/{event_id}`
- `/api/v1/stream/operations/{operation_id}`

事件类型：

- `event.version.created`
- `event.status.changed`
- `branch.updated`
- `pricing.assessment.created`
- `advice.review.changed`
- `operation.progress`
- `operation.completed`

客户端处理规则：

- `event.version.created` -> invalidates dashboard/workbench
- `branch.updated` -> invalidates workbench only
- `operation.progress` -> updates transient operation store
- `operation.completed` -> invalidates related query keys and closes optimistic state

## 8.6 前端 store 规格

### ui-workbench-store

字段：

- `selectedBranchId`
- `selectedHorizon`
- `groupFilter`
- `heatmapAssetClass`
- `rightPanelMode`

### operation-store

字段：

- `byOperationId`
- `lastSeenEventId`

不允许把服务端事实数据存进长期 client store。

## 8.7 组件边界

建议组件：

- `EventHeaderServer`
- `BaselineCardServer`
- `EvidenceTickerClient`
- `BranchTreeClient`
- `GroupReactionMatrixClient`
- `PricingStateCardClient`
- `MarketHeatmapClient`
- `AdviceListServer`
- `AdviceApprovalPanelClient`
- `ReplayTimelineClient`

原则：

- 数据归集尽量在 server component
- 高交互组件只接最小必要 props
- 大组件按域拆，不按视觉块随意拼

## 9. 权限与审计实现规格

## 9.1 角色矩阵

- `researcher`
  - 可创建事件
  - 可发起实验
  - 可查看研究版输出

- `pm_investment`
  - 可查看投委会版
  - 可发起重评估

- `risk_manager`
  - 可查看风控版
  - 可审批高风险建议

- `auditor`
  - 只读审计和回放

- `admin`
  - 组织级管理

## 9.2 Advice 审批规则

- `critical` 事件 + `opportunity/defense` 建议 -> 必须人工审批
- `watch/abstain` 建议 -> 可系统发布到研究版
- 审批动作必须写：
  - `audit_logs`
  - `advice_cards.reviewed_by`
  - `advice_cards.reviewed_at`
  - outbox

## 10. 性能与容量规格

## 10.1 API 目标

- 事件首页 P95：`< 400ms`
- 工作台投影 P95：`< 800ms`
- 长任务提交接口 P95：`< 200ms`
- SSE 首条进度事件：`< 1s`

## 10.2 Projection 刷新目标

- 常规增量更新：`< 10s`
- 重大事件首次建档首版输出：`< 3min`

## 10.3 前端预算

- workbench 初始 JS 尽量控制在按路由切分后的可接受范围内
- ECharts、AG Grid、React Flow 必须动态拆包

## 11. 测试矩阵

## 11.1 数据库

- 约束测试
- 迁移回滚测试
- 索引命中验证

## 11.2 API

- 合同测试
- 权限测试
- 幂等测试
- 分页测试

## 11.3 Workflow

- workflow 单测
- activity 单测
- replay 测试
- signal/update/query 测试

## 11.4 前端

- 路由权限测试
- DAL 安全测试
- query invalidation 测试
- SSE 集成测试
- 回放页大数据量性能测试

## 12. 第一批必须先实现的内容

P0 建议按这个顺序落地：

1. PostgreSQL schema 和 Alembic 初版
2. `events / event_versions / evidence / branches / operations` API
3. `EventIntakeWorkflow` 和 `EventReplayWorkflow`
4. `event_dashboard_projection` 和 `event_workbench_projection`
5. 前端事件首页和工作台首版
6. SSE 进度流
7. Advice 审批流
8. 审计回放最小闭环

## 13. 继续细化时最值得优先输出的文件

如果下一步继续深入，最值得直接生成的是：

1. `db-schema.sql` 或 Alembic 初始迁移草案
2. OpenAPI `yaml/json`
3. Temporal workflow 接口和输入输出类型
4. 前端 route 的 DTO 定义和 query key 常量

这 4 份一旦落出来，项目就从“技术方案”正式进入“可开工实现”的阶段。
