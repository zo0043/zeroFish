# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> Sprint 5 逐文件实现清单  
> 版本：v1.0  
> 日期：2026-03-18

## 1. 文档目的

把 [sprint-backlog.md](/home/zo0043/github/zeroFish/sprint-backlog.md) 中 `Sprint 5` 的 Story 下钻到文件级，实现“分析引擎 P0 可以直接按文件开工”。

本清单只覆盖：

- `S5-1` 群体模板执行化
- `S5-2` GroupStateSnapshot
- `S5-3` GroupReactionActivity
- `S5-4` 定价状态与市场影响
- `S5-5` Advice Drafts

## 2. Sprint 5 目标

Sprint 5 结束时，仓库必须满足：

1. 8 类群体模板已从“静态 seed”升级为“可执行模板”
2. 可基于事件、版本、分支和基线生成群体状态快照
3. 可生成结构化群体反应矩阵
4. 可生成定价状态评估
5. 可生成市场影响映射
6. 可生成 `trade / hedge / wait / abstain` 四类建议卡
7. workbench projection 可聚合真实分析摘要
8. Sprint 6 前端可以直接消费真实 workbench 数据，而不是 mock

Sprint 5 不做：

- 历史事件学习框架
- 跨事件不变量发现
- 复杂反事实实验
- 高级校准和长期偏差学习
- 完整组合风险映射

## 3. 当前基线约束

Sprint 5 默认建立在 Sprint 4 已完成的前提上：

- workflow-worker 已可运行
- intake/replay/lifecycle workflow 已可执行
- projection 和 outbox 已存在
- dashboard/workbench 已经具备 projection 读取入口

Sprint 5 必须遵守：

1. 分析结果必须结构化落库，不能把自由文本当系统状态。
2. P0 以可解释、可控、可审计为优先，不追求复杂自治 agent。
3. 模板、快照、反应、评估、建议必须分层，不能混成一张大表或一个大 payload。
4. workbench projection 需要的是“摘要视图”，而不是把所有事实表原样塞进 `jsonb`。

## 4. 关键对象边界

Sprint 5 重点围绕以下对象：

- `analysis.group_templates`
- `analysis.group_state_snapshots`
- `analysis.group_reactions`
- `analysis.pricing_state_assessments`
- `analysis.market_impacts`
- `advice.advice_cards`
- `read_models.event_workbench_projection`

对象边界必须明确：

- `group_templates` 是长期模板
- `group_state_snapshots` 是当前版本/分支下的状态快照
- `group_reactions` 是基于状态和事件的行为输出
- `pricing_state_assessments` 是市场定价层判断
- `market_impacts` 是资产层映射
- `advice_cards` 是决策输出

## 5. 模板与规则文件清单

### 5.1 `services/api/app/domain/group_template_catalog.py`

- 动作：`新建`
- 对应 Story：`S5-1`
- 负责人泳道：`Data`
- 目的：
  - 固化 8 类群体模板的业务字段口径
  - 让模板字段定义与 seed、ORM、分析逻辑对齐
- 至少定义：
  - `group_code`
  - `display_name`
  - `objective`
  - `risk_preference`
  - `information_access`
  - `reaction_lag`
  - `execution_constraints`
  - `error_patterns`
  - `amplifier_role`
- 验收：
  - 模板字段定义有单一事实来源

### 5.2 `services/api/app/domain/group_template_versions.py`

- 动作：`新建`
- 对应 Story：`S5-1`
- 负责人泳道：`Data`
- 目的：
  - 提供模板版本号和版本切换策略
- 当前阶段最少能力：
  - 当前生效模板版本常量
  - 模板版本与事件版本解耦
- 验收：
  - 后续调整模板不会污染历史分析结果

### 5.3 `services/api/app/domain/group_rules.py`

- 动作：`新建`
- 对应 Story：`S5-1`, `S5-2`, `S5-3`
- 负责人泳道：`Data`
- 目的：
  - 承载 P0 规则化分析逻辑入口
- 至少提供：
  - 风险偏好映射规则
  - 拥挤度解释规则
  - 反应窗口映射规则
  - 被迫交易概率启发式规则
- 验收：
  - 分析引擎逻辑不散落在 activity 各处

## 6. Analysis Contracts 文件清单

### 6.1 `services/workflow-worker/app/activities/contracts.py`

- 动作：`更新`
- 对应 Story：`S5-2`, `S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 补齐分析活动的输入输出模型
- 至少新增：
  - `GroupStateSnapshotInput`
  - `GroupStateSnapshotResult`
  - `GroupReactionInput`
  - `GroupReactionResult`
  - `PricingAssessmentInput`
  - `PricingAssessmentResult`
  - `MarketImpactInput`
  - `MarketImpactResult`
  - `AdviceDraftInput`
  - `AdviceDraftResult`
- 验收：
  - 分析 activity 间的上下游协议稳定

### 6.2 `services/api/app/contracts.py`

- 动作：`更新`
- 对应 Story：`S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`BE-API`
- 目的：
  - 补齐前端将消费的分析 DTO
- 重点检查：
  - `GroupReaction`
  - `GroupReactionListResponse`
  - `PricingStateResponse`
  - `MarketImpact`
  - `MarketImpactListResponse`
  - `AdviceCard`
  - `AdviceListResponse`
  - `EventWorkbenchResponse`
- 验收：
  - workbench 相关响应模型字段不再反复变动

## 7. Repository 文件清单

### 7.1 `services/api/app/infrastructure/db/repositories/group_templates.py`

- 动作：`更新`
- 对应 Story：`S5-1`
- 负责人泳道：`BE-API`
- 目的：
  - 支持模板版本读取和查询
- 至少实现：
  - `list_active_group_templates`
  - `get_group_template_by_code`
  - `get_group_templates_by_version`
- 验收：
  - analysis activity 可稳定读取模板

### 7.2 `services/api/app/infrastructure/db/repositories/analysis.py`

- 动作：`新建`
- 对应 Story：`S5-2`, `S5-3`, `S5-4`
- 负责人泳道：`BE-API`
- 目的：
  - 集中分析事实表读写
- 至少实现：
  - `create_group_state_snapshots`
  - `list_group_state_snapshots`
  - `create_group_reactions`
  - `list_group_reactions`
  - `create_pricing_state_assessment`
  - `get_latest_pricing_state_assessment`
  - `create_market_impacts`
  - `list_market_impacts`
- 验收：
  - 分析 activity 不直接写 ORM

### 7.3 `services/api/app/infrastructure/db/repositories/advice.py`

- 动作：`新建`
- 对应 Story：`S5-5`
- 负责人泳道：`BE-API`
- 目的：
  - 集中建议卡读写
- 至少实现：
  - `create_advice_cards`
  - `list_advice_cards`
  - `get_advice_card`
  - `update_advice_review_status`
- 验收：
  - advice 读写不散落在分析逻辑中

### 7.4 `services/api/app/infrastructure/db/repositories/read_models.py`

- 动作：`更新`
- 对应 Story：`S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`BE-API`
- 目的：
  - 支持 workbench projection 中分析摘要的 upsert 和读取
- 至少补齐：
  - `update_workbench_analysis_summary`
  - `get_workbench_projection_or_none`
- 验收：
  - Sprint 5 分析结果可稳定进入 projection

## 8. Activity 文件清单

### 8.1 `services/workflow-worker/app/activities/group_states.py`

- 动作：`新建`
- 对应 Story：`S5-2`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 生成群体状态快照
- 输入最少包含：
  - `event_id`
  - `event_version_id`
  - `branch_id`
  - `baseline_snapshot_id`
  - `group_template_version`
- 输出最少包含：
  - `group_code`
  - `group_state`
  - `crowding_score`
  - `forced_action_probability`
  - `constraints`
  - `reaction_window`
- 验收：
  - 不同版本/分支下能生成不同群体状态

### 8.2 `services/workflow-worker/app/activities/group_reactions.py`

- 动作：`新建`
- 对应 Story：`S5-3`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 基于群体状态快照生成结构化群体反应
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
- 必须保证：
  - 不以自由文本作为唯一结果
  - 输出可直接落库
- 验收：
  - `group_reactions` 返回真实矩阵数据

### 8.3 `services/workflow-worker/app/activities/pricing.py`

- 动作：`新建`
- 对应 Story：`S5-4`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 生成定价状态评估
- 至少支持四档：
  - `unpriced`
  - `partially_priced`
  - `priced`
  - `overpriced`
- 输出最少包含：
  - `state`
  - `confidence`
  - `reason_summary`
  - `squeeze_risk`
  - `liquidity_fragility`
- 验收：
  - `pricing-state` 接口可返回真实数据

### 8.4 `services/workflow-worker/app/activities/market_impacts.py`

- 动作：`新建`
- 对应 Story：`S5-4`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 把群体反应映射到资产层
- 最少覆盖资产：
  - `rates`
  - `equities`
  - `fx`
  - `commodities`
  - `credit`
- 每条影响至少包含：
  - `asset_class`
  - `asset_key`
  - `direction`
  - `intensity`
  - `time_horizon`
  - `primary_drivers`
- 验收：
  - `market-impacts` 不再为空实现

### 8.5 `services/workflow-worker/app/activities/advice.py`

- 动作：`新建`
- 对应 Story：`S5-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 生成建议卡草稿
- 建议类型固定：
  - `trade`
  - `hedge`
  - `wait`
  - `abstain`
- 每条建议必须包含：
  - `title`
  - `advice_type`
  - `thesis`
  - `target_scope`
  - `trigger_conditions`
  - `invalidation_conditions`
  - `major_risks`
  - `confidence`
  - `review_status`
- 验收：
  - 建议输出不只包含方向，还包含触发和失效条件

## 9. Workflow 编排文件清单

### 9.1 `services/workflow-worker/app/workflows/event_intake.py`

- 动作：`更新`
- 对应 Story：`S5-2`, `S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 把 Sprint 5 分析链接入 intake workflow
- 新增步骤：
  - 调 `group_states` activity
  - 调 `group_reactions` activity
  - 调 `pricing` activity
  - 调 `market_impacts` activity
  - 调 `advice` activity
  - 刷新 workbench projection
- 验收：
  - 创建事件后可直接得到首轮 workbench 数据

### 9.2 `services/workflow-worker/app/workflows/event_replay.py`

- 动作：`更新`
- 对应 Story：`S5-2`, `S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 把完整分析链接入 replay workflow
- 必须保证：
  - replay 会生成新的状态快照、群体反应、定价状态、市场影响、建议卡
  - 旧版本数据不会被覆盖
- 验收：
  - 重评估后能稳定生成新分析版本

### 9.3 `services/workflow-worker/app/workflows/contracts.py`

- 动作：`更新`
- 对应 Story：`S5-2` 到 `S5-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 补齐 intake/replay 流程中分析结果引用字段
- 验收：
  - workflow 输出结构能承载新的分析对象引用

## 10. API 查询文件清单

### 10.1 `services/api/app/application/analysis/queries.py`

- 动作：`更新`
- 对应 Story：`S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`BE-API`
- 目的：
  - 从事实表或 projection 中读取真实分析数据
- 至少实现或完善：
  - `list_group_reactions_query`
  - `get_pricing_state_query`
  - `list_market_impacts_query`
  - `list_advice_query`
- 当前阶段要求：
  - 返回真实落库对象
  - 不再依赖空数组或 placeholder
- 验收：
  - 前端联调时这些接口已经可用

### 10.2 `services/api/app/application/events/queries.py`

- 动作：`更新`
- 对应 Story：`S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`BE-API`
- 目的：
  - 完善 `get_event_workbench_query`
- `workbench` 至少包含：
  - 分支树摘要
  - 群体矩阵摘要
  - 定价状态摘要
  - 热力图摘要
  - 建议摘要
- 验收：
  - workbench 查询结构稳定，前端可直接消费

### 10.3 `services/api/app/api/routes/analysis.py`

- 动作：`更新`
- 对应 Story：`S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`BE-API`
- 目的：
  - 确保所有分析路由都走真实 query
- 必须检查：
  - 不再 import `*_empty`
  - 不再 import placeholder
  - 响应 DTO 与最新 contracts 一致
- 验收：
  - 分析路由能稳定为 Sprint 6 前端提供数据

## 11. Read Model 文件清单

### 11.1 `services/api/app/read_models/workbench.py`

- 动作：`更新`
- 对应 Story：`S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 把 Sprint 5 的分析结果汇总进 workbench projection
- 必须聚合：
  - `branch_tree_summary`
  - `group_reaction_matrix_summary`
  - `pricing_state_summary`
  - `heatmap_summary`
  - `advice_summary`
- 当前阶段：
  - 以“摘要可用”为目标，不追求压缩到最终最优结构
- 验收：
  - 前端不需要跨五类分析表自行拼装

### 11.2 `services/api/app/infrastructure/db/projection_contracts.py`

- 动作：`更新`
- 对应 Story：`S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`Data`, `BE-API`
- 目的：
  - 补齐 workbench projection 的分析摘要字段
- 验收：
  - projection payload 结构在 Sprint 5 结束后固定

## 12. Domain 与规则支持文件清单

### 12.1 `services/api/app/domain/analysis_rules.py`

- 动作：`新建`
- 对应 Story：`S5-2`, `S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`Data`
- 目的：
  - 汇总 P0 分析规则函数
- 可包含：
  - `derive_group_state`
  - `derive_group_reaction`
  - `classify_pricing_state`
  - `map_market_impacts`
  - `draft_advice_candidates`
- 验收：
  - 核心分析规则有单独模块，不散落在 activity 中

### 12.2 `services/api/app/domain/analysis_constants.py`

- 动作：`新建`
- 对应 Story：`S5-4`, `S5-5`
- 负责人泳道：`Data`
- 目的：
  - 固定 P0 常量和枚举映射
- 至少包含：
  - 定价状态枚举映射
  - 市场影响强度枚举映射
  - 建议类型枚举映射
  - 默认置信度阈值
- 验收：
  - 魔法字符串和魔法数不散落在多个文件

## 13. 测试文件清单

### 13.1 `services/workflow-worker/tests/test_group_state_activity.py`

- 动作：`新建`
- 对应 Story：`S5-2`
- 负责人泳道：`QA`
- 最少场景：
  - 同一模板在不同 baseline 下输出不同状态
  - 输出字段完整
- 验收：
  - 群体状态 activity 有单测保护

### 13.2 `services/workflow-worker/tests/test_group_reaction_activity.py`

- 动作：`新建`
- 对应 Story：`S5-3`
- 负责人泳道：`QA`
- 最少场景：
  - 返回结构化 reaction 列表
  - 各群体允许存在分歧
  - 返回字段完整
- 验收：
  - reaction 不会回退成自由文本或空结构

### 13.3 `services/workflow-worker/tests/test_pricing_activity.py`

- 动作：`新建`
- 对应 Story：`S5-4`
- 负责人泳道：`QA`
- 最少场景：
  - 输出合法四档定价状态
  - 返回置信度和原因摘要
- 验收：
  - 定价状态分类逻辑可回归

### 13.4 `services/workflow-worker/tests/test_market_impacts_activity.py`

- 动作：`新建`
- 对应 Story：`S5-4`
- 负责人泳道：`QA`
- 最少场景：
  - 覆盖五类资产
  - 每条影响包含方向、强度、时间窗
- 验收：
  - 市场影响映射不回退为空

### 13.5 `services/workflow-worker/tests/test_advice_activity.py`

- 动作：`新建`
- 对应 Story：`S5-5`
- 负责人泳道：`QA`
- 最少场景：
  - 返回四类建议之一
  - 必带触发条件和失效条件
  - 支持 `wait` 和 `abstain`
- 验收：
  - 建议卡不会只输出方向而缺关键风控字段

### 13.6 `services/api/tests/api/test_analysis_queries_api.py`

- 动作：`更新`
- 对应 Story：`S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`QA`
- 最少新增场景：
  - `group-reactions` 返回非空结构
  - `pricing-state` 返回合法四档
  - `market-impacts` 覆盖至少一类资产
  - `advice` 返回非空且包含失效条件
- 验收：
  - API 层分析结果可回归

### 13.7 `services/api/tests/integration/test_workbench_projection.py`

- 动作：`新建`
- 对应 Story：`S5-3`, `S5-4`, `S5-5`
- 负责人泳道：`QA`
- 最少场景：
  - intake 完成后 workbench projection 包含分析摘要
  - replay 完成后 workbench projection 更新到新版本
- 验收：
  - projection 不只是更新分支树，而是真正承载分析摘要

## 14. 文档与说明文件

### 14.1 `services/workflow-worker/README.md`

- 动作：`更新`
- 对应 Story：`S5-2` 到 `S5-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 说明分析 activity 的边界和当前 P0 规则化方案
- 必须说明：
  - 为何 P0 采用规则/结构化方式
  - 哪些能力留给 P1/P2
- 验收：
  - 团队对 P0 分析引擎边界理解一致

### 14.2 `implementation-spec.md`

- 动作：`按需更新`
- 对应 Story：`S5-1` 到 `S5-5`
- 负责人泳道：`Data`
- 目的：
  - 如果最终落地的分析字段、建议结构、workbench 摘要结构与规格有必要调整，则同步更新
- 验收：
  - 文档与实际实现保持一致

## 15. Sprint 5 推荐实施顺序

建议按以下顺序执行：

1. 固定模板和规则文件
2. 更新 analysis contracts
3. 新建 analysis/advice repositories
4. 实现 `group_states` activity
5. 实现 `group_reactions` activity
6. 实现 `pricing` 和 `market_impacts` activity
7. 实现 `advice` activity
8. 把分析链接入 intake/replay workflow
9. 更新 workbench projection
10. 更新 API queries 和 analysis 路由
11. 补 activity、API、projection 测试

原因：

- 先固化输入和规则，再写 activity，避免结果 shape 反复变化
- 先打通事实表落库，再更新 projection，排障更简单
- 前端依赖的 `workbench` 结构必须在 Sprint 5 末尾前固定

## 16. Sprint 5 合并门槛

Sprint 5 只有在以下条件全部满足时才能视为完成：

1. 8 类群体模板已可执行化
2. 群体状态快照可落库
3. 群体反应可落库并可查询
4. 定价状态可落库并可查询
5. 市场影响可落库并可查询
6. 建议卡可落库并可查询
7. workbench projection 已包含分析摘要
8. analysis 相关测试已通过

## 17. Sprint 5 输出给 Sprint 6 的交接物

Sprint 5 结束时，必须明确交付给 Sprint 6：

- 稳定的 `EventWorkbenchResponse`
- 稳定的群体矩阵摘要结构
- 稳定的定价状态摘要结构
- 稳定的热力图摘要结构
- 稳定的建议摘要结构
- 至少 2 到 3 个可演示样例事件

若以上交接物不完整：

- Sprint 6 前端会继续依赖 mock
- 前端 query key、组件 props 和 SSE 刷新策略都会返工
