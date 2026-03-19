# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> Sprint 2 逐文件实现清单  
> 版本：v1.0  
> 日期：2026-03-18

## 1. 文档目的

把 [sprint-backlog.md](/home/zo0043/github/zeroFish/sprint-backlog.md) 中 `Sprint 2` 的 Story 下钻到文件级，实现“数据事实层可以直接按文件开工”。

本清单只覆盖：

- `S2-1` P0 数据模型冻结
- `S2-2` 第二版 Alembic 迁移
- `S2-3` ORM 与仓储基础
- `S2-4` 群体模板 Seed
- `S2-5` 数据库测试基线

## 2. Sprint 2 目标

Sprint 2 结束时，仓库必须满足：

1. P0 数据 schema 已冻结
2. 第二版 Alembic 已完整落地
3. `evidence / analysis / advice / audit / read_models` 已落库
4. ORM 与迁移对齐
5. 8 类群体模板 seed 可执行
6. projection 和 outbox 结构可供 Sprint 3/4 直接使用
7. 数据库自动化测试具备最小回归保障

Sprint 2 不做：

- 大规模业务 API 改造
- Temporal 工作流实现
- 前端页面联调
- 复杂分析逻辑实现

## 3. 设计约束

Sprint 2 必须遵守以下约束：

1. 当前仓库已存在 `services/api/alembic` 和 `services/api/app/infrastructure/db/models.py`，Sprint 2 以增量扩展为主，不做数据库层大搬家。
2. P0 必须先把 PostgreSQL 作为事实源打稳，不提前引入 OpenSearch、ClickHouse、图数据库的实现依赖。
3. projection 和 outbox 必须本 Sprint 落地，否则 Sprint 4 的 workflow 和 Sprint 6 的前端会返工。
4. 不要在这一 Sprint 提前把 `models.py` 拆成复杂包结构；先保证迁移、模型、测试三者一致。

## 4. Sprint 2 涉及的核心对象

本 Sprint 需要新增或正式落地以下对象：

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

## 5. 迁移文件清单

### 5.1 `services/api/alembic/versions/20260318_0002_analysis_evidence_read_models.py`

- 动作：`新建`
- 对应 Story：`S2-2`
- 负责人泳道：`Data`
- 目的：
  - 作为第二版核心迁移
  - 一次性落下 P0 剩余事实表、projection 表和 outbox 表
- 必须创建的 schema：
  - `evidence`
  - `analysis`
  - `advice`
  - `read_models`
  - `audit` 下的新增表
- 必须创建的表：
  - `evidence.evidence_items`
  - `evidence.evidence_claims`
  - `evidence.evidence_claim_relations`
  - `analysis.baseline_context_snapshots`
  - `analysis.group_templates`
  - `analysis.group_state_snapshots`
  - `analysis.group_reactions`
  - `analysis.pricing_state_assessments`
  - `analysis.market_impacts`
  - `advice.advice_cards`
  - `audit.audit_logs`
  - `audit.outbox_events`
  - `read_models.event_dashboard_projection`
  - `read_models.event_workbench_projection`
- 最少索引要求：
  - `evidence_items`：
    - `(workspace_id, source_type, published_at desc)`
    - `content_hash`
    - `external_id`
  - `group_reactions`：
    - `(event_id, event_version_id)`
    - 唯一约束 `version + branch + group + window`
  - `advice_cards`：
    - `(event_id, event_version_id, output_mode)`
    - `(review_status, created_at)`
  - `outbox_events`：
    - `(published_at nulls first, created_at)`
    - `(aggregate_type, aggregate_id)`
  - `read_models.event_dashboard_projection`：
    - `event_id` 唯一
    - `updated_at`
  - `read_models.event_workbench_projection`：
    - `(event_id, event_version_id)` 唯一或业务唯一
- 最少字段要求：
  - 不把关键过滤字段只放进 `json/jsonb`
  - 所有时间一律 `timezone=True`
  - append-only 表不做软删除字段
- 验收：
  - 从空库可 `upgrade head`
  - 回滚后可恢复到 `20260317_0001`
  - 新表与实现规格一致

## 6. 数据模型文件清单

### 6.1 `services/api/app/domain/enums.py`

- 动作：`更新`
- 对应 Story：`S2-2`, `S2-3`
- 负责人泳道：`BE-API`
- 目的：
  - 补齐新增表需要的枚举
- 预计新增枚举：
  - `EvidenceSourceType`
  - `EvidenceClaimType`
  - `SubjectType`
  - `MacroRegime`
  - `PricingStateHint`
  - `ReactionWindow` 或 `Horizon`
  - `AdviceType`
  - `AdviceReviewStatus`
  - `OutputMode`
  - `OutboxEventType`
- 验收：
  - 迁移、ORM、Pydantic 合同对枚举命名一致

### 6.2 `services/api/app/infrastructure/db/models.py`

- 动作：`更新`
- 对应 Story：`S2-3`
- 负责人泳道：`BE-API`
- 目的：
  - 为 Sprint 2 新增所有表补 ORM
- 必须新增的 ORM 类：
  - `EvidenceItem`
  - `EvidenceClaim`
  - `EvidenceClaimRelation`
  - `BaselineContextSnapshot`
  - `GroupTemplate`
  - `GroupStateSnapshot`
  - `GroupReaction`
  - `PricingStateAssessment`
  - `MarketImpact`
  - `AdviceCard`
  - `AuditLog`
  - `OutboxEvent`
  - `EventDashboardProjection`
  - `EventWorkbenchProjection`
- 必须建立的关系：
  - `Event -> EvidenceClaim` 间接逻辑外键支撑
  - `Event -> BaselineContextSnapshot`
  - `EventVersion -> GroupStateSnapshot`
  - `EventVersion -> GroupReaction`
  - `EventVersion -> PricingStateAssessment`
  - `EventVersion -> MarketImpact`
  - `EventVersion -> AdviceCard`
- 实现要求：
  - 继续沿用 `TimestampMixin`
  - 尽量显式 `Index` 和 `UniqueConstraint`
  - 宽投影字段允许 `JSON`
- 验收：
  - ORM 与迁移严格对齐
  - 不出现“迁移有表、模型无类”或相反情况

### 6.3 `services/api/app/infrastructure/db/__init__.py`

- 动作：`更新`
- 对应 Story：`S2-3`
- 负责人泳道：`BE-API`
- 目的：
  - 导出新增数据库对象，便于后续 repository 和服务层使用
- 验收：
  - 下游模块可统一从 db 包导入模型

## 7. 数据种子与初始化文件清单

### 7.1 `services/api/app/infrastructure/db/seeds/__init__.py`

- 动作：`新建`
- 对应 Story：`S2-4`
- 负责人泳道：`Data`
- 目的：
  - 形成标准 seed 包入口
- 验收：
  - 后续可继续加别的基础 seed，而不污染脚本层

### 7.2 `services/api/app/infrastructure/db/seeds/group_templates.py`

- 动作：`新建`
- 对应 Story：`S2-4`
- 负责人泳道：`Data`
- 目的：
  - 固定 8 类群体模板
- 必须包含的 8 类群体：
  - 政策/监管群体
  - 宏观交易型资金
  - 长线配置型资金
  - CTA/量化/趋势资金
  - 做市与流动性提供者
  - 企业套保/实体经济群体
  - 媒体/卖方/信息中介
  - 散户/社媒情绪群体
- 每条模板最少字段：
  - `group_code`
  - `name`
  - `objective`
  - `risk_preference`
  - `information_access`
  - `reaction_lag`
  - `constraints`
  - `error_patterns`
  - `amplifier_role`
- 验收：
  - 模板内容可被业务层直接读取
  - 字段命名与实现规格保持一致

### 7.3 `services/api/scripts/seed_group_templates.py`

- 动作：`新建`
- 对应 Story：`S2-4`
- 负责人泳道：`Data`, `BE-API`
- 目的：
  - 通过脚本写入或更新群体模板 seed
- 实现要求：
  - 幂等执行
  - 按 `group_code` upsert
  - 可以指定 `workspace_id` 或全局模板策略
- 验收：
  - 连续执行不会产生重复模板

### 7.4 `services/api/README.md`

- 动作：`更新`
- 对应 Story：`S2-4`
- 负责人泳道：`BE-API`
- 目的：
  - 补充 seed 执行说明
- 最少新增内容：
  - 如何执行数据库迁移
  - 如何执行 group template seed
- 验收：
  - 不需要翻代码就能完成初始化

## 8. Projection 与 Outbox 相关文件清单

### 8.1 `services/api/app/infrastructure/db/projection_contracts.py`

- 动作：`新建`
- 对应 Story：`S2-1`, `S2-3`
- 负责人泳道：`Data`, `BE-API`
- 目的：
  - 固定 projection 的字段口径
- 至少定义：
  - `EventDashboardProjectionPayload`
  - `EventWorkbenchProjectionPayload`
- 当前阶段不负责刷新逻辑，只负责数据 shape 约束
- 验收：
  - Sprint 4 做 projection updater 时不再重新发明字段结构

### 8.2 `services/api/app/infrastructure/db/outbox_contracts.py`

- 动作：`新建`
- 对应 Story：`S2-1`, `S2-3`
- 负责人泳道：`Data`, `BE-API`
- 目的：
  - 固定 outbox 事件类型和 payload 基本结构
- 第一批事件类型：
  - `event.created`
  - `event.version.created`
  - `event.state.changed`
  - `branch.updated`
  - `group.reaction.created`
  - `pricing.assessment.created`
  - `advice.review.changed`
  - `operation.progress`
  - `operation.completed`
- 验收：
  - Sprint 4 的 outbox consumer 和 SSE publisher 可以直接复用

## 9. 仓储基础文件清单

### 9.1 `services/api/app/infrastructure/db/repositories/__init__.py`

- 动作：`新建`
- 对应 Story：`S2-3`
- 负责人泳道：`BE-API`
- 目的：
  - 形成 repository 包入口
- 验收：
  - Sprint 3 应用层拆分时可直接挂接 repository

### 9.2 `services/api/app/infrastructure/db/repositories/base.py`

- 动作：`新建`
- 对应 Story：`S2-3`
- 负责人泳道：`BE-API`
- 目的：
  - 提供基础 repository 抽象和通用会话方法
- 最少能力：
  - `add`
  - `flush`
  - `commit`
  - `get_by_id`
- 验收：
  - 后续 repository 不会重复造基础 DB 操作

### 9.3 `services/api/app/infrastructure/db/repositories/group_templates.py`

- 动作：`新建`
- 对应 Story：`S2-3`, `S2-4`
- 负责人泳道：`BE-API`
- 目的：
  - 提供群体模板读取和 upsert 能力
- 验收：
  - Sprint 5 分析引擎可直接读取模板

### 9.4 `services/api/app/infrastructure/db/repositories/outbox.py`

- 动作：`新建`
- 对应 Story：`S2-3`
- 负责人泳道：`BE-API`
- 目的：
  - 提供 outbox 记录写入和基本查询能力
- 验收：
  - Sprint 3 起写命令时可同步写 outbox

### 9.5 `services/api/app/infrastructure/db/repositories/projections.py`

- 动作：`新建`
- 对应 Story：`S2-3`
- 负责人泳道：`BE-API`
- 目的：
  - 提供 projection 表的读写入口骨架
- 当前阶段只需：
  - `upsert_dashboard_projection`
  - `upsert_workbench_projection`
  - `get_dashboard_projection`
  - `get_workbench_projection`
- 验收：
  - Sprint 4 直接在此基础上补刷新逻辑

## 10. 数据库测试文件清单

### 10.1 `services/api/tests/db/__init__.py`

- 动作：`新建`
- 对应 Story：`S2-5`
- 负责人泳道：`QA`
- 目的：
  - 建立数据库测试包
- 验收：
  - 数据库测试与 API 测试分层清晰

### 10.2 `services/api/tests/db/test_migrations.py`

- 动作：`新建`
- 对应 Story：`S2-5`
- 负责人泳道：`QA`
- 目的：
  - 验证升级、回滚和 head 一致性
- 最少场景：
  - 空库升级到 head
  - 从 head 回滚到 `20260317_0001`
  - 再次升级到 head
- 验收：
  - Alembic 迁移链可往返

### 10.3 `services/api/tests/db/test_schema_constraints.py`

- 动作：`新建`
- 对应 Story：`S2-5`
- 负责人泳道：`QA`
- 目的：
  - 测约束和唯一性
- 最少场景：
  - `group_templates.group_code` 唯一性
  - `outbox_events` 关键键值约束
  - `event_dashboard_projection.event_id` 唯一性
  - `group_reactions` 唯一维度约束
- 验收：
  - 关键业务唯一约束可被测试保护

### 10.4 `services/api/tests/db/test_seed_group_templates.py`

- 动作：`新建`
- 对应 Story：`S2-4`, `S2-5`
- 负责人泳道：`QA`
- 目的：
  - 验证 seed 幂等和字段完整性
- 最少场景：
  - 首次 seed 成功
  - 二次 seed 不产生重复
  - 8 类模板全部存在
- 验收：
  - 模板初始化逻辑可重复执行

### 10.5 `services/api/tests/db/test_projection_tables.py`

- 动作：`新建`
- 对应 Story：`S2-5`
- 负责人泳道：`QA`
- 目的：
  - 验证 projection 表字段和 upsert 路径可用
- 最少场景：
  - dashboard projection 可写可查
  - workbench projection 可写可查
- 验收：
  - projection 表不是“只建不用”的空壳

## 11. API 合同和配置相关文件

### 11.1 `openapi-v1-initial.yaml`

- 动作：`按需更新`
- 对应 Story：`S2-1`
- 负责人泳道：`BE-API`
- 目的：
  - 如果 Sprint 2 新增的枚举或字段已经明确进入 P0 API 返回，则同步合同
- 当前阶段建议：
  - 不在 Sprint 2 大改接口路径
  - 仅补未来 Sprint 3/5 需要但当前已冻结的数据枚举
- 验收：
  - 合同与数据模型不严重背离

### 11.2 `implementation-spec.md`

- 动作：`按需更新`
- 对应 Story：`S2-1`
- 负责人泳道：`Data`
- 目的：
  - 如果实际落库字段相对实现规格有必要调整，需同步反映
- 验收：
  - 规格文档与最终落库设计一致

## 12. Sprint 2 推荐实施顺序

建议按以下顺序执行：

1. 冻结 P0 表清单和字段口径
2. 更新 `domain/enums.py`
3. 编写第二版 Alembic 迁移
4. 更新 `models.py`
5. 新建 projection/outbox contracts
6. 新建 repository 基础骨架
7. 新建 group template seeds 和脚本
8. 补数据库测试
9. 更新 README 和规格文档

原因：

- 先迁移后模型，可以避免模型定义反复漂移
- 先固定 projection/outbox 结构，Sprint 3/4 才不会重复返工
- seed 和测试必须在迁移稳定后再补

## 13. Sprint 2 合并门槛

Sprint 2 只有在以下条件全部满足时才能视为完成：

1. 第二版 Alembic 已合并
2. 新增表全部有 ORM
3. projection/outbox 结构已落地
4. 8 类群体模板 seed 可执行
5. 升级/回滚测试通过
6. 数据库约束测试通过
7. README 已补迁移和 seed 说明

## 14. Sprint 2 输出给 Sprint 3/4 的交接物

Sprint 2 结束时，必须明确交付给后续 Sprint：

- 稳定的 PostgreSQL 事实模型
- 稳定的 projection 表结构
- 稳定的 outbox 事件结构
- 群体模板基础数据
- ORM 和 repository 基础层
- 数据库测试基线

如果以上任何一项缺失：

- Sprint 3 的 API 会反复改表
- Sprint 4 的 workflow 和 SSE 会重新定义数据 shape
- Sprint 5 的分析引擎会失去统一输入结构
