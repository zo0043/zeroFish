# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> Sprint 3 逐文件实现清单  
> 版本：v1.0  
> 日期：2026-03-18

## 1. 文档目的

把 [sprint-backlog.md](/home/zo0043/github/zeroFish/sprint-backlog.md) 中 `Sprint 3` 的 Story 下钻到文件级，实现“核心业务 API 可以直接按文件开工”。

本清单只覆盖：

- `S3-1` 应用层按领域拆分
- `S3-2` 事件创建与操作受理
- `S3-3` 事件查询接口
- `S3-4` 证据接入
- `S3-5` 分支管理
- `S3-6` 事件控制命令

## 2. Sprint 3 目标

Sprint 3 结束时，仓库必须满足：

1. 应用层不再以单一 `core_records.py` 承载全部逻辑
2. `POST /api/v1/events` 已改成真正的异步命令受理语义
3. 事件、版本、时间线、操作查询可真实使用
4. `attachEvidence` 不再是 placeholder
5. 分支创建、编辑和读取已具备核心约束
6. `re-evaluate / freeze / resume / cancel` 命令已可用
7. 分析查询接口不再返回纯空实现
8. Sprint 4 可在此基础上直接接入 workflow，而不是重写 API

Sprint 3 不做：

- Temporal workflow 具体实现
- projection consumer 和 SSE 真实事件源
- 复杂群体分析逻辑
- 完整审批流和 OIDC

## 3. 当前基线约束

当前仓库状态：

- 已有 `services/api/app/api/routes/*.py` 路由骨架
- 已有 `services/api/app/application/core_records.py`
- 已有 `events / event_versions / scenario_branches / operations` ORM
- 若 Sprint 2 已完成，则应已有 `evidence / analysis / advice / read_models / outbox`

Sprint 3 必须遵守：

1. 路由层只做参数解析、依赖注入和响应模型绑定，不继续累积业务逻辑。
2. 业务逻辑必须开始按领域拆分，避免继续向 `core_records.py` 追加。
3. 所有写操作尽量按“命令受理”语义设计，为 Sprint 4 workflow 接入留接口稳定面。
4. `dashboard/workbench` 即使 Sprint 3 先做最小真实版本，也不能把长期方案绑定成跨十几张表临时拼接。

## 4. Sprint 3 涉及的核心接口

本 Sprint 需要真正实现或改造的接口：

- `GET /api/v1/events`
- `POST /api/v1/events`
- `GET /api/v1/events/{event_id}`
- `GET /api/v1/events/{event_id}/versions`
- `GET /api/v1/events/{event_id}/timeline`
- `GET /api/v1/events/{event_id}/audit`
- `POST /api/v1/events/{event_id}/evidence`
- `POST /api/v1/events/{event_id}/re-evaluate`
- `POST /api/v1/events/{event_id}/freeze`
- `POST /api/v1/events/{event_id}/resume`
- `GET /api/v1/events/{event_id}/branches`
- `POST /api/v1/events/{event_id}/branches`
- `PATCH /api/v1/events/{event_id}/branches/{branch_id}`
- `GET /api/v1/operations/{operation_id}`
- `POST /api/v1/operations/{operation_id}/cancel`
- `GET /api/v1/events/{event_id}/dashboard`
- `GET /api/v1/events/{event_id}/workbench`
- `GET /api/v1/events/{event_id}/group-reactions`
- `GET /api/v1/events/{event_id}/pricing-state`
- `GET /api/v1/events/{event_id}/market-impacts`
- `GET /api/v1/events/{event_id}/advice`

## 5. 应用层拆分文件清单

### 5.1 `services/api/app/application/core_records.py`

- 动作：`缩减或退役`
- 对应 Story：`S3-1`
- 负责人泳道：`BE-API`
- 目的：
  - 逐步把现有逻辑迁出
  - 保留少量兼容导出或临时桥接逻辑
- 要求：
  - 不再新增核心业务能力到该文件
  - 对外路由引用逐步切换到新模块
- 验收：
  - Sprint 3 结束时该文件不再是核心实现承载点

### 5.2 `services/api/app/application/events/__init__.py`

- 动作：`新建`
- 对应 Story：`S3-1`
- 负责人泳道：`BE-API`
- 目的：
  - 形成事件域应用层包入口
- 验收：
  - 路由层可从该包统一导入事件域逻辑

### 5.3 `services/api/app/application/events/commands.py`

- 动作：`新建`
- 对应 Story：`S3-1`, `S3-2`, `S3-4`, `S3-6`
- 负责人泳道：`BE-API`
- 目的：
  - 承载事件域命令逻辑
- 至少实现：
  - `create_event_command`
  - `attach_evidence_command`
  - `re_evaluate_event_command`
  - `freeze_event_command`
  - `resume_event_command`
- 要求：
  - 输入使用 contracts DTO 或领域输入对象
  - 写操作统一返回 operation 相关结果
  - 为 Sprint 4 预留 `workflow_id` 填充点
- 验收：
  - 路由层无需直接操作 ORM

### 5.4 `services/api/app/application/events/queries.py`

- 动作：`新建`
- 对应 Story：`S3-1`, `S3-3`
- 负责人泳道：`BE-API`
- 目的：
  - 承载事件域读取逻辑
- 至少实现：
  - `list_events_query`
  - `get_event_query`
  - `list_event_versions_query`
  - `get_event_timeline_query`
  - `get_event_audit_query`
  - `get_event_dashboard_query`
  - `get_event_workbench_query`
- 验收：
  - 事件读取逻辑与写逻辑分离

### 5.5 `services/api/app/application/branches/__init__.py`

- 动作：`新建`
- 对应 Story：`S3-1`
- 负责人泳道：`BE-API`
- 目的：
  - 形成分支域包入口
- 验收：
  - 分支逻辑不再混在事件域命令中

### 5.6 `services/api/app/application/branches/commands.py`

- 动作：`新建`
- 对应 Story：`S3-1`, `S3-5`
- 负责人泳道：`BE-API`
- 目的：
  - 处理分支创建和编辑
- 至少实现：
  - `create_branch_command`
  - `update_branch_command`
- 必须包含的业务约束：
  - 同一事件仅一个主分支
  - `parent_branch_id` 必须属于同一事件
  - 概率范围限制在 `0..1`
- 验收：
  - 分支更新不再依赖零散 SQLAlchemy 操作

### 5.7 `services/api/app/application/branches/queries.py`

- 动作：`新建`
- 对应 Story：`S3-1`, `S3-5`
- 负责人泳道：`BE-API`
- 目的：
  - 读取分支列表和分支树
- 至少实现：
  - `list_branches_query`
  - `build_branch_tree_query`
- 验收：
  - `GET branches` 不再依赖旧文件中的散装函数

### 5.8 `services/api/app/application/operations/__init__.py`

- 动作：`新建`
- 对应 Story：`S3-1`
- 负责人泳道：`BE-API`
- 目的：
  - 形成操作域包入口

### 5.9 `services/api/app/application/operations/service.py`

- 动作：`新建`
- 对应 Story：`S3-1`, `S3-2`, `S3-3`, `S3-6`
- 负责人泳道：`BE-API`
- 目的：
  - 统一 operation 创建、查询、取消
- 至少实现：
  - `create_operation`
  - `get_operation`
  - `cancel_operation`
  - `find_by_idempotency_key`
- 要求：
  - 统一 `accepted/running/succeeded/failed/cancelled`
  - 为 Sprint 4 预留 workflow 运行态字段
- 验收：
  - 所有写命令都经由统一 operation 服务生成记录

### 5.10 `services/api/app/application/analysis/__init__.py`

- 动作：`新建`
- 对应 Story：`S3-1`
- 负责人泳道：`BE-API`
- 目的：
  - 形成分析域包入口

### 5.11 `services/api/app/application/analysis/queries.py`

- 动作：`新建`
- 对应 Story：`S3-1`
- 负责人泳道：`BE-API`
- 目的：
  - 承载最小分析查询逻辑
- 至少实现：
  - `list_group_reactions_query`
  - `get_pricing_state_query`
  - `list_market_impacts_query`
  - `list_advice_query`
- 当前阶段要求：
  - 优先返回真实落库数据
  - 如果 projection 尚未完全接入，允许最小事实表查询
  - 禁止继续返回纯空实现
- 验收：
  - `analysis.py` 路由不再调用 `*_empty` 或 `*_placeholder`

### 5.12 `services/api/app/application/audit/__init__.py`

- 动作：`新建`
- 对应 Story：`S3-1`
- 负责人泳道：`BE-API`
- 目的：
  - 形成审计域包入口

### 5.13 `services/api/app/application/audit/queries.py`

- 动作：`新建`
- 对应 Story：`S3-3`
- 负责人泳道：`BE-API`
- 目的：
  - 读取事件审计日志
- 至少实现：
  - `get_event_audit_query`
- 验收：
  - `/events/{id}/audit` 不再依赖 placeholder

## 6. Repository 文件清单

### 6.1 `services/api/app/infrastructure/db/repositories/events.py`

- 动作：`新建`
- 对应 Story：`S3-1`, `S3-2`, `S3-3`
- 负责人泳道：`BE-API`
- 目的：
  - 封装事件主档、版本、状态迁移的读写
- 至少实现：
  - `list_events`
  - `get_event`
  - `create_event`
  - `create_event_version`
  - `append_state_transition`
  - `list_event_versions`
  - `list_event_timeline_parts`
- 验收：
  - 事件域应用层不直接写 SQLAlchemy 查询

### 6.2 `services/api/app/infrastructure/db/repositories/branches.py`

- 动作：`新建`
- 对应 Story：`S3-5`
- 负责人泳道：`BE-API`
- 目的：
  - 封装分支读写
- 至少实现：
  - `list_branches_by_event`
  - `get_branch`
  - `create_branch`
  - `update_branch`
  - `unset_primary_for_event`
- 验收：
  - 分支主从切换规则集中管理

### 6.3 `services/api/app/infrastructure/db/repositories/evidence.py`

- 动作：`新建`
- 对应 Story：`S3-4`
- 负责人泳道：`BE-API`
- 目的：
  - 封装证据写入和绑定
- 至少实现：
  - `create_evidence_item`
  - `create_evidence_claim`
  - `list_event_evidence_claims`
- 验收：
  - 证据逻辑不直接散落在命令函数里

### 6.4 `services/api/app/infrastructure/db/repositories/operations.py`

- 动作：`新建或扩展`
- 对应 Story：`S3-2`, `S3-3`, `S3-6`
- 负责人泳道：`BE-API`
- 目的：
  - 提供 operation 级别数据访问
- 至少实现：
  - `get_operation`
  - `create_operation`
  - `update_operation_status`
  - `find_operation_by_idempotency_key`
- 验收：
  - 所有命令路径可复用同一 operation 数据访问层

### 6.5 `services/api/app/infrastructure/db/repositories/audit.py`

- 动作：`新建`
- 对应 Story：`S3-3`, `S3-4`, `S3-5`, `S3-6`
- 负责人泳道：`BE-API`
- 目的：
  - 记录和读取审计日志
- 至少实现：
  - `append_audit_log`
  - `list_audit_logs_for_event`
- 验收：
  - Sprint 3 起所有关键写操作都能留痕

### 6.6 `services/api/app/infrastructure/db/repositories/read_models.py`

- 动作：`新建或扩展`
- 对应 Story：`S3-3`
- 负责人泳道：`BE-API`
- 目的：
  - 提供 dashboard/workbench projection 查询入口
- 至少实现：
  - `get_event_dashboard_projection`
  - `get_event_workbench_projection`
- 当前阶段：
  - 若 projection 尚未刷新，可返回空壳对象或显式 unavailable 状态
  - 不要在 repository 层偷偷回退为复杂跨表拼接
- 验收：
  - Sprint 4 刷新 projection 后无需再改查询接口签名

## 7. 路由文件清单

### 7.1 `services/api/app/api/routes/events.py`

- 动作：`更新`
- 对应 Story：`S3-2`, `S3-3`, `S3-4`, `S3-6`
- 负责人泳道：`BE-API`
- 必须调整：
  - `create_event` 改为调用新 `events.commands`
  - `get_event` 改为调用新 `events.queries`
  - `get_event_dashboard` 改为调用 projection 查询
  - `get_event_timeline` 改为真实查询
  - `list_event_versions` 改为真实查询
  - `get_event_audit` 改为真实查询
  - `attach_evidence` 去掉 `not_implemented`
  - `re_evaluate_event` 改为命令受理语义
  - `freeze_event` 和 `resume_event` 改为统一命令服务
- 验收：
  - 该文件不再内嵌临时 `from app.application.core_records import ...placeholder`

### 7.2 `services/api/app/api/routes/branches.py`

- 动作：`更新`
- 对应 Story：`S3-5`
- 负责人泳道：`BE-API`
- 必须调整：
  - `list_branches` 调新 queries
  - `create_branch` 调新 commands
  - `update_branch` 调新 commands
- 验收：
  - 分支约束都由应用层统一保证

### 7.3 `services/api/app/api/routes/operations.py`

- 动作：`更新`
- 对应 Story：`S3-3`, `S3-6`
- 负责人泳道：`BE-API`
- 必须调整：
  - `get_operation` 调统一 operation service
  - `cancel_operation` 只允许取消可取消状态
- 验收：
  - 操作查询和取消使用统一服务层

### 7.4 `services/api/app/api/routes/analysis.py`

- 动作：`更新`
- 对应 Story：`S3-3`
- 负责人泳道：`BE-API`
- 必须调整：
  - `get_event_workbench` 改为真实查询入口
  - `list_group_reactions` 去掉 `list_group_reactions_empty`
  - `get_pricing_state` 去掉 placeholder
  - `list_market_impacts` 去掉 `list_market_impacts_empty`
  - `list_advice` 去掉 `list_advice_empty`
- 当前阶段限制：
  - `createExperiment` 仍可保持未实现，因为不在 Sprint 3 关键路径
- 验收：
  - 分析查询接口都能返回真实结构化数据

### 7.5 `services/api/app/api/router.py`

- 动作：`按需更新`
- 对应 Story：`S3-1`
- 负责人泳道：`BE-API`
- 目的：
  - 确认新模块拆分后路由聚合保持稳定
- 验收：
  - 无路由遗漏或冲突

## 8. Contracts 与 DTO 文件清单

### 8.1 `services/api/app/contracts.py`

- 动作：`更新`
- 对应 Story：`S3-2`, `S3-3`, `S3-4`, `S3-5`, `S3-6`
- 负责人泳道：`BE-API`
- 目的：
  - 确保新数据路径的请求/响应 DTO 完整
- 重点检查：
  - `AcceptedOperationResponse`
  - `EventDashboardResponse`
  - `EventWorkbenchResponse`
  - `AttachEvidenceRequest`
  - `BranchListResponse`
  - `OperationResponse`
  - `GroupReactionListResponse`
  - `PricingStateResponse`
  - `MarketImpactListResponse`
  - `AdviceListResponse`
- 当前阶段：
  - 如果 Sprint 2 已冻结数据 shape，则只做必要补齐，不大改字段命名
- 验收：
  - 路由返回模型与新应用层输出一致

### 8.2 `openapi-v1-initial.yaml`

- 动作：`按需更新`
- 对应 Story：`S3-2` 到 `S3-6`
- 负责人泳道：`BE-API`
- 目的：
  - 如果 Sprint 3 明确了命令/查询语义差异，需要同步合同
- 当前阶段建议：
  - 保持路径稳定
  - 仅调整响应语义和必要字段
- 验收：
  - 合同与真实 API 行为一致

## 9. 审计与 Outbox 文件清单

### 9.1 `services/api/app/infrastructure/db/outbox_contracts.py`

- 动作：`更新`
- 对应 Story：`S3-2`, `S3-4`, `S3-5`, `S3-6`
- 负责人泳道：`BE-API`
- 目的：
  - 补齐 Sprint 3 开始实际会写入的事件 payload 结构
- 至少补齐：
  - `event.created`
  - `event.state.changed`
  - `branch.updated`
  - `operation.progress`
  - `operation.completed`
- 验收：
  - Sprint 4 的 consumer 不需要反推写入结构

### 9.2 `services/api/app/infrastructure/db/repositories/outbox.py`

- 动作：`更新`
- 对应 Story：`S3-2`, `S3-4`, `S3-5`, `S3-6`
- 负责人泳道：`BE-API`
- 目的：
  - 提供命令执行时同步写 outbox 的能力
- 至少实现：
  - `append_outbox_event`
  - `append_many_outbox_events`
- 验收：
  - 写命令可以和主事务一起落 outbox

## 10. 测试文件清单

### 10.1 `services/api/tests/api/test_events_api.py`

- 动作：`新建`
- 对应 Story：`S3-2`, `S3-3`, `S3-4`, `S3-6`
- 负责人泳道：`QA`
- 最少场景：
  - 创建事件返回 `202`
  - 相同 `Idempotency-Key` 不重复创建
  - 获取事件详情成功
  - 获取事件时间线成功
  - 附加证据成功
  - 冻结/恢复状态变更成功
- 验收：
  - 事件主路径具备自动化保障

### 10.2 `services/api/tests/api/test_branches_api.py`

- 动作：`新建`
- 对应 Story：`S3-5`
- 负责人泳道：`QA`
- 最少场景：
  - 创建分支成功
  - 非同事件 `parent_branch_id` 拒绝
  - 设置新主分支后旧主分支取消主标记
  - 非法概率值被拒绝
- 验收：
  - 分支约束有自动化保护

### 10.3 `services/api/tests/api/test_operations_api.py`

- 动作：`新建`
- 对应 Story：`S3-3`, `S3-6`
- 负责人泳道：`QA`
- 最少场景：
  - 查询 operation 成功
  - 已完成 operation 不可取消
  - running/accepted operation 可取消
- 验收：
  - 操作状态管理不回退

### 10.4 `services/api/tests/api/test_analysis_queries_api.py`

- 动作：`新建`
- 对应 Story：`S3-3`
- 负责人泳道：`QA`
- 最少场景：
  - workbench 查询返回结构化数据
  - group reactions 不为空壳
  - pricing state 返回合法枚举
  - market impacts 返回列表结构
  - advice 返回列表结构
- 验收：
  - Sprint 3 后 analysis 路由不再是纯占位

### 10.5 `services/api/tests/api/test_audit_api.py`

- 动作：`新建`
- 对应 Story：`S3-3`, `S3-4`, `S3-5`, `S3-6`
- 负责人泳道：`QA`
- 最少场景：
  - 事件创建后可查到审计记录
  - 附加证据后可查到审计记录
  - 分支更新后可查到审计记录
- 验收：
  - Sprint 3 起关键写操作都可追溯

## 11. README 与文档同步文件

### 11.1 `services/api/README.md`

- 动作：`更新`
- 对应 Story：`S3-1` 到 `S3-6`
- 负责人泳道：`BE-API`
- 目的：
  - 说明新的应用层结构
  - 说明新测试文件和命令语义
- 验收：
  - 读者能理解为何 `createEvent` 返回 `202`

### 11.2 `implementation-spec.md`

- 动作：`按需更新`
- 对应 Story：`S3-2` 到 `S3-6`
- 负责人泳道：`BE-API`
- 目的：
  - 若 Sprint 3 对命令语义、时间线组成、审计输出有细节确认，则同步更新
- 验收：
  - 文档和实际实现不出现明显背离

## 12. Sprint 3 推荐实施顺序

建议按以下顺序执行：

1. 新建 `application/*` 域目录
2. 新建 `repositories/events.py / branches.py / evidence.py / audit.py / operations.py`
3. 更新 `events.py / branches.py / operations.py` 路由
4. 重写 `POST /events` 的 operation 受理语义
5. 实现事件查询和时间线
6. 实现证据接入
7. 实现分支创建与编辑
8. 实现冻结、恢复、重评估、取消
9. 更新 `analysis.py` 去掉 placeholder
10. 补 API 测试和审计测试

原因：

- 先拆应用层和 repository，后续每个路由改造才不会反复返工
- `POST /events` 的命令语义是 Sprint 4 workflow 接入的前提
- `analysis.py` 可以后置，因为 Sprint 3 先保证主读写链路稳定

## 13. Sprint 3 合并门槛

Sprint 3 只有在以下条件全部满足时才能视为完成：

1. 路由层已切到新应用层模块
2. `POST /events` 返回 `202 + operation`
3. `attachEvidence` 已真实实现
4. 分支管理已可用且有核心约束
5. 冻结、恢复、重评估、取消操作已可用
6. 事件、时间线、审计、操作查询已可用
7. analysis 查询接口不再纯 placeholder
8. API 测试已覆盖主路径

## 14. Sprint 3 输出给 Sprint 4 的交接物

Sprint 3 结束时，必须明确交付给 Sprint 4：

- 稳定的命令受理接口
- 稳定的 operation 状态模型
- 稳定的事件时间线与审计写入方式
- 稳定的分支写入规则
- 稳定的 analysis 查询 DTO
- 已可写入的 outbox 事件

若以上交接物不完整：

- Sprint 4 接 workflow 时需要重写 API
- projection 和 SSE 事件类型会反复变化
- 前端的 contracts 会继续漂移
