# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> Sprint 4 逐文件实现清单  
> 版本：v1.0  
> 日期：2026-03-18

## 1. 文档目的

把 [sprint-backlog.md](/home/zo0043/github/zeroFish/sprint-backlog.md) 中 `Sprint 4` 的 Story 下钻到文件级，实现“workflow、projection、SSE 可以直接按文件开工”。

本清单只覆盖：

- `S4-1` Workflow Worker 初始化
- `S4-2` EventIntakeWorkflow
- `S4-3` EventReplayWorkflow
- `S4-4` EventLifecycleWorkflow
- `S4-5` Outbox、Projection、SSE

## 2. Sprint 4 目标

Sprint 4 结束时，仓库必须满足：

1. `services/workflow-worker` 已能作为独立进程运行
2. `EventIntakeWorkflow` 可驱动事件创建后的首轮耐久流程
3. `EventReplayWorkflow` 可驱动重评估并生成新版本
4. `EventLifecycleWorkflow` 能持有事件长期状态并接收 signal/query
5. outbox consumer 能消费事件并刷新 projection
6. `dashboard/workbench` 查询已切换到 projection 读取
7. SSE 已从静态示例升级为真实事件流
8. Sprint 5 可以在此基础上直接落分析引擎，不必返工异步底座

Sprint 4 不做：

- 深度群体分析逻辑
- 历史学习框架
- 完整 OIDC 和审批权限
- 前端复杂页面实现

## 3. 当前基线约束

Sprint 4 默认建立在 Sprint 3 已完成的前提上：

- API 写命令已具备 `202 + operation` 受理语义
- 操作记录、审计记录、outbox 表已存在
- projection 表已存在但尚未真实刷新
- `services/workflow-worker` 已有工程骨架但还没有真正业务 workflow

Sprint 4 必须遵守：

1. workflow 代码里禁止直接做数据库读写、网络请求、LLM 调用和文件系统副作用。
2. 所有副作用必须下沉到 activity。
3. projection 的查询入口签名应在本 Sprint 固定，不再让前端依赖跨表拼装。
4. SSE 事件类型必须与 outbox 事件类型形成稳定映射。

## 4. Workflow Worker 文件清单

### 4.1 `services/workflow-worker/pyproject.toml`

- 动作：`更新`
- 对应 Story：`S4-1`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 补齐 Temporal worker 真正需要的依赖
- 推荐补充：
  - `temporalio`
  - `pydantic`
  - `sqlalchemy` 仅供 activity 侧复用时使用
  - `asyncpg` 或通过 API service 共用数据库层
  - `structlog` 或日志依赖
- 验收：
  - worker 能独立安装和运行

### 4.2 `services/workflow-worker/README.md`

- 动作：`更新`
- 对应 Story：`S4-1`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 说明 worker 启动方式、注册哪些 workflow、与 API 的边界
- 必须说明：
  - 哪些逻辑放 workflow
  - 哪些逻辑放 activity
  - 如何本地启动 worker
- 验收：
  - 新成员不会把业务副作用错误写进 workflow

### 4.3 `services/workflow-worker/app/config.py`

- 动作：`更新`
- 对应 Story：`S4-1`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 固定 worker 读取的环境变量
- 最少配置：
  - `TEMPORAL_HOST`
  - `TEMPORAL_NAMESPACE`
  - `TEMPORAL_TASK_QUEUE`
  - `DATABASE_URL`
  - `REDIS_URL`
- 验收：
  - worker 与 API 的运行参数命名一致

### 4.4 `services/workflow-worker/app/main.py`

- 动作：`更新`
- 对应 Story：`S4-1`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 作为 worker 启动入口
- 必须完成：
  - 创建 Temporal client
  - 注册 workflows
  - 注册 activities
  - 启动 worker
- 验收：
  - 本地执行 worker 命令后能监听 task queue

### 4.5 `services/workflow-worker/app/task_queue.py`

- 动作：`新建`
- 对应 Story：`S4-1`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 固定 task queue 名称，避免 API 与 worker 字符串漂移
- 至少定义：
  - `EVENT_ENGINE_TASK_QUEUE`
- 验收：
  - API 和 worker 使用同一常量

## 5. Workflow 类型与协议文件清单

### 5.1 `services/workflow-worker/app/workflows/__init__.py`

- 动作：`新建`
- 对应 Story：`S4-1`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 形成 workflow 包入口

### 5.2 `services/workflow-worker/app/workflows/contracts.py`

- 动作：`新建`
- 对应 Story：`S4-1`, `S4-2`, `S4-3`, `S4-4`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 固定 workflow 输入输出模型
- 至少定义：
  - `EventIntakeInput`
  - `EventIntakeResult`
  - `EventReplayInput`
  - `EventReplayResult`
  - `EventLifecycleBootstrapInput`
  - `LifecycleStatusSnapshot`
- 验收：
  - API 调度 workflow 时不直接传裸 dict

### 5.3 `services/workflow-worker/app/workflow_ids.py`

- 动作：`新建`
- 对应 Story：`S4-1`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 固定 workflow id 生成规则
- 至少提供：
  - `build_event_intake_workflow_id`
  - `build_event_lifecycle_workflow_id`
  - `build_event_replay_workflow_id`
- 验收：
  - workflow id 命名在 API、worker、测试中一致

## 6. Intake Workflow 文件清单

### 6.1 `services/workflow-worker/app/workflows/event_intake.py`

- 动作：`新建`
- 对应 Story：`S4-2`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 实现事件创建后的首轮耐久流程
- 最少流程步骤：
  1. 校验输入
  2. 记录 operation 进入 `running`
  3. 初始化或补全事件上下文
  4. 调 `SnapshotBaselineContextActivity`
  5. 调 `BuildScenarioTreeActivity`
  6. 调 `PersistInitialVersionActivity` 或等价 activity
  7. 触发最小分析链占位
  8. 刷新 projection
  9. 更新 operation 为 `succeeded/failed`
- 必须约束：
  - 所有副作用通过 activity
  - 捕获异常并更新 operation 失败状态
- 验收：
  - 创建事件后 worker 能完成一条完整 intake 链路

### 6.2 `services/workflow-worker/app/workflows/event_replay.py`

- 动作：`新建`
- 对应 Story：`S4-3`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 实现事件重评估工作流
- 最少流程步骤：
  1. 读取 replay 输入
  2. operation 进入 `running`
  3. 重新生成分析版本
  4. 刷新 projection
  5. 写 outbox
  6. 更新 operation 状态
- 验收：
  - `re-evaluate` 能真实产出新版本

### 6.3 `services/workflow-worker/app/workflows/event_lifecycle.py`

- 动作：`新建`
- 对应 Story：`S4-4`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 维护每个事件的长期状态机 workflow
- 必须包含：
  - workflow state
  - signal handlers
  - query handlers
- 第一批 signal：
  - `add_evidence`
  - `freeze_event`
  - `resume_event`
  - `request_replay`
- 第一批 query：
  - `get_current_status`
  - `get_latest_version_id`
  - `get_latest_operation_id`
- 当前阶段：
  - 可不做 `continue_as_new`
  - 但必须预留 history 增长后的扩展位
- 验收：
  - 生命周期控制不再依赖 API 层同步更新数据库

## 7. Activity 文件清单

### 7.1 `services/workflow-worker/app/activities/__init__.py`

- 动作：`新建`
- 对应 Story：`S4-1`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 形成 activity 包入口

### 7.2 `services/workflow-worker/app/activities/contracts.py`

- 动作：`新建`
- 对应 Story：`S4-2`, `S4-3`, `S4-4`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 固定 activity 输入输出模型
- 至少定义：
  - baseline snapshot input/output
  - branch tree build input/output
  - persist version input/output
  - projection refresh input/output
  - operation status update input/output
- 验收：
  - workflow 与 activity 之间不直接传裸 ORM 对象

### 7.3 `services/workflow-worker/app/activities/operations.py`

- 动作：`新建`
- 对应 Story：`S4-2`, `S4-3`, `S4-4`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 处理 operation 状态更新
- 至少实现：
  - `mark_operation_running`
  - `mark_operation_succeeded`
  - `mark_operation_failed`
  - `mark_operation_cancelled`
- 验收：
  - workflow 生命周期中的 operation 更新有统一落点

### 7.4 `services/workflow-worker/app/activities/baseline.py`

- 动作：`新建`
- 对应 Story：`S4-2`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 生成或持久化 baseline snapshot
- 当前阶段：
  - 可先做最小规则版本
- 验收：
  - intake 流程后数据库中能查到 baseline snapshot

### 7.5 `services/workflow-worker/app/activities/scenario.py`

- 动作：`新建`
- 对应 Story：`S4-2`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 初始化主分支和至少三个备选分支
- 最少能力：
  - 生成 `base`
  - 生成 `escalation`
  - 生成 `deescalation`
  - 生成 `tail` 或 `delayed`
- 验收：
  - 新事件不再只有一个 base branch

### 7.6 `services/workflow-worker/app/activities/versions.py`

- 动作：`新建`
- 对应 Story：`S4-2`, `S4-3`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 创建初始版本和重评估版本
- 至少实现：
  - `create_initial_event_version`
  - `create_replay_event_version`
- 验收：
  - intake/replay 都通过统一 activity 创建版本

### 7.7 `services/workflow-worker/app/activities/outbox.py`

- 动作：`新建`
- 对应 Story：`S4-2`, `S4-3`, `S4-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 写 workflow 关键 outbox 事件
- 至少实现：
  - `emit_event_created`
  - `emit_event_version_created`
  - `emit_operation_progress`
  - `emit_operation_completed`
- 验收：
  - Sprint 4 的 consumer 和 SSE 有真实事件可消费

### 7.8 `services/workflow-worker/app/activities/projections.py`

- 动作：`新建`
- 对应 Story：`S4-2`, `S4-3`, `S4-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 触发或直接执行 projection 刷新
- 至少实现：
  - `refresh_dashboard_projection`
  - `refresh_workbench_projection`
- 验收：
  - workflow 结束后 projection 会被更新

### 7.9 `services/workflow-worker/app/activities/evidence.py`

- 动作：`新建`
- 对应 Story：`S4-4`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 处理 lifecycle signal 中的 evidence 关联后续动作
- 当前阶段：
  - 允许先做最小版本，只完成事件绑定和 replay 请求派发
- 验收：
  - `add_evidence` signal 不会成为空操作

## 8. API 侧调度文件清单

### 8.1 `services/api/app/core/config.py`

- 动作：`更新`
- 对应 Story：`S4-1`
- 负责人泳道：`BE-API`
- 目的：
  - 增加 Temporal 连接配置
- 至少配置：
  - `TEMPORAL_HOST`
  - `TEMPORAL_NAMESPACE`
  - `TEMPORAL_TASK_QUEUE`
- 验收：
  - API 可正确读取 workflow 调度配置

### 8.2 `services/api/app/infrastructure/temporal/__init__.py`

- 动作：`新建`
- 对应 Story：`S4-1`
- 负责人泳道：`BE-API`
- 目的：
  - 形成 Temporal 客户端基础包

### 8.3 `services/api/app/infrastructure/temporal/client.py`

- 动作：`新建`
- 对应 Story：`S4-1`
- 负责人泳道：`BE-API`
- 目的：
  - 提供 API 侧 Temporal client 获取逻辑
- 至少实现：
  - `get_temporal_client`
  - 连接复用策略
- 验收：
  - API 路径可稳定调度 workflow

### 8.4 `services/api/app/infrastructure/temporal/dispatch.py`

- 动作：`新建`
- 对应 Story：`S4-2`, `S4-3`, `S4-4`
- 负责人泳道：`BE-API`
- 目的：
  - 封装 workflow 启动、signal 发送和 query 访问
- 至少实现：
  - `start_event_intake_workflow`
  - `start_event_replay_workflow`
  - `signal_event_lifecycle_add_evidence`
  - `signal_event_lifecycle_freeze`
  - `signal_event_lifecycle_resume`
  - `signal_event_lifecycle_request_replay`
- 验收：
  - 应用层不直接拼 Temporal SDK 细节

### 8.5 `services/api/app/api/dependencies.py`

- 动作：`更新`
- 对应 Story：`S4-1`
- 负责人泳道：`BE-API`
- 目的：
  - 如有需要，增加 Temporal client 依赖注入
- 当前阶段：
  - 可选择不直接把 client 暴露到路由，而只在应用层内部使用
- 验收：
  - Temporal 调度方式在 API 内部有统一入口

### 8.6 `services/api/app/application/events/commands.py`

- 动作：`更新`
- 对应 Story：`S4-2`, `S4-3`, `S4-4`
- 负责人泳道：`BE-API`
- 目的：
  - 把 Sprint 3 的命令受理真正接到 workflow
- 必须调整：
  - `create_event_command` 启动 intake workflow
  - `re_evaluate_event_command` 启动 replay workflow
  - `attach_evidence_command` 优先发 lifecycle signal 或创建 replay operation
  - `freeze_event_command` 发 freeze signal
  - `resume_event_command` 发 resume signal
- 验收：
  - API 不再只是“写库假装异步”

### 8.7 `services/api/app/application/operations/service.py`

- 动作：`更新`
- 对应 Story：`S4-2`, `S4-3`, `S4-4`
- 负责人泳道：`BE-API`
- 目的：
  - 扩展 operation 状态支持 workflow 运行态
- 必须支持：
  - `accepted -> running -> succeeded/failed/cancelled`
  - `workflow_id` 持久化
  - `stage` 和 `progress` 更新
- 验收：
  - 操作页未来能展示真实进度

## 9. Projection 刷新与查询文件清单

### 9.1 `services/api/app/read_models/__init__.py`

- 动作：`新建`
- 对应 Story：`S4-5`
- 负责人泳道：`BE-Workflow`, `BE-API`
- 目的：
  - 形成 read model 包入口

### 9.2 `services/api/app/read_models/dashboard.py`

- 动作：`新建`
- 对应 Story：`S4-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 根据事实表组装 dashboard projection payload
- 至少实现：
  - `build_dashboard_projection_payload`
  - `refresh_dashboard_projection`
- 验收：
  - dashboard projection 可被稳定刷新

### 9.3 `services/api/app/read_models/workbench.py`

- 动作：`新建`
- 对应 Story：`S4-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 根据事实表组装 workbench projection payload
- 当前阶段：
  - 允许先只聚合分支树、基础 analysis 摘要、最新建议摘要
- 验收：
  - workbench 查询开始真正依赖 projection

### 9.4 `services/api/app/infrastructure/db/repositories/read_models.py`

- 动作：`更新`
- 对应 Story：`S4-5`
- 负责人泳道：`BE-API`
- 目的：
  - 把 Sprint 2 的骨架补成可真实读写的 projection repository
- 至少补齐：
  - `upsert_dashboard_projection`
  - `upsert_workbench_projection`
  - `get_dashboard_projection_or_none`
  - `get_workbench_projection_or_none`
- 验收：
  - projection 刷新路径可落库

### 9.5 `services/api/app/application/events/queries.py`

- 动作：`更新`
- 对应 Story：`S4-5`
- 负责人泳道：`BE-API`
- 目的：
  - 把 dashboard/workbench 查询切换到 projection
- 要求：
  - 先查 projection
  - 如 projection 缺失，返回明确 unavailable 或 initializing 状态
  - 不要继续偷偷回退到复杂跨表动态拼装
- 验收：
  - 前端之后将稳定依赖 projection 模型

## 10. Outbox Consumer 与 SSE 文件清单

### 10.1 `services/api/app/infrastructure/outbox/__init__.py`

- 动作：`新建`
- 对应 Story：`S4-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 形成 outbox 处理包入口

### 10.2 `services/api/app/infrastructure/outbox/consumer.py`

- 动作：`新建`
- 对应 Story：`S4-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 消费未发布的 outbox 事件
- 至少实现：
  - 拉取未发布事件
  - 逐条 dispatch
  - 标记已发布
  - 基础重试和失败记录
- 验收：
  - outbox 不再只是落库不消费

### 10.3 `services/api/app/infrastructure/outbox/dispatcher.py`

- 动作：`新建`
- 对应 Story：`S4-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 根据事件类型分发到 projection 刷新和 SSE 发布
- 至少处理：
  - `event.created`
  - `event.version.created`
  - `event.state.changed`
  - `branch.updated`
  - `operation.progress`
  - `operation.completed`
- 验收：
  - projection 刷新和 SSE 发送共用同一分发逻辑

### 10.4 `services/api/app/infrastructure/streaming/__init__.py`

- 动作：`新建`
- 对应 Story：`S4-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 形成流式推送包入口

### 10.5 `services/api/app/infrastructure/streaming/sse_bus.py`

- 动作：`新建`
- 对应 Story：`S4-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 管理 SSE 订阅和消息分发
- 至少能力：
  - 发布事件到 event channel
  - 发布事件到 operation channel
  - 订阅 event channel
  - 订阅 operation channel
- 当前阶段：
  - 可用进程内总线
  - 后续再升级为 Redis pub/sub 或更稳方案
- 验收：
  - SSE 路由不再只能返回一条静态消息

### 10.6 `services/api/app/api/routes/streams.py`

- 动作：`更新`
- 对应 Story：`S4-5`
- 负责人泳道：`BE-API`, `BE-Workflow`
- 目的：
  - 接入真实 SSE 数据源
- 必须调整：
  - 去掉 `_single_event_stream` 纯演示逻辑
  - 改从 `sse_bus` 或等效发布器订阅
  - 支持事件和操作两个频道
  - 输出真实 event name / id / data
- 验收：
  - 创建事件、更新 operation 时订阅端能收到真实消息

## 11. 测试文件清单

### 11.1 `services/workflow-worker/tests/__init__.py`

- 动作：`新建`
- 对应 Story：`S4-1`
- 负责人泳道：`QA`
- 目的：
  - 建立 worker 测试包

### 11.2 `services/workflow-worker/tests/test_event_intake_workflow.py`

- 动作：`新建`
- 对应 Story：`S4-2`
- 负责人泳道：`QA`
- 最少场景：
  - 正常 intake 成功
  - activity 失败后 workflow 失败
  - operation 状态变为 `running/succeeded/failed`
- 验收：
  - intake workflow 主路径有测试保护

### 11.3 `services/workflow-worker/tests/test_event_replay_workflow.py`

- 动作：`新建`
- 对应 Story：`S4-3`
- 负责人泳道：`QA`
- 最少场景：
  - replay 成功
  - 失败时 operation 标记失败
- 验收：
  - replay 路径可回归

### 11.4 `services/workflow-worker/tests/test_event_lifecycle_workflow.py`

- 动作：`新建`
- 对应 Story：`S4-4`
- 负责人泳道：`QA`
- 最少场景：
  - `add_evidence` signal 生效
  - `freeze_event` 和 `resume_event` 改变状态
  - query 返回当前状态
- 验收：
  - lifecycle workflow 的 signal/query 有自动化覆盖

### 11.5 `services/api/tests/integration/test_projection_refresh.py`

- 动作：`新建`
- 对应 Story：`S4-5`
- 负责人泳道：`QA`
- 最少场景：
  - outbox 事件触发 dashboard projection 刷新
  - outbox 事件触发 workbench projection 刷新
- 验收：
  - projection 刷新链路可回归

### 11.6 `services/api/tests/integration/test_sse_streams.py`

- 动作：`新建`
- 对应 Story：`S4-5`
- 负责人泳道：`QA`
- 最少场景：
  - 订阅 event stream 能收到 `event.version.created`
  - 订阅 operation stream 能收到 `operation.progress` 和 `operation.completed`
- 验收：
  - SSE 路由不再是演示接口

## 12. 文档与配置同步文件

### 12.1 `services/workflow-worker/README.md`

- 动作：`更新`
- 对应 Story：`S4-1` 到 `S4-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 增加 workflow 启动、测试和调试说明
- 验收：
  - worker 的运行方式可直接照文档执行

### 12.2 `services/api/README.md`

- 动作：`更新`
- 对应 Story：`S4-1` 到 `S4-5`
- 负责人泳道：`BE-API`
- 目的：
  - 说明 API 与 worker 的关系
  - 说明 projection 查询和 SSE 变化
- 验收：
  - 前后端或测试同学知道为何 dashboard/workbench 改读 projection

### 12.3 `implementation-spec.md`

- 动作：`按需更新`
- 对应 Story：`S4-1` 到 `S4-5`
- 负责人泳道：`BE-Workflow`
- 目的：
  - 如果 workflow signal/query/update、projection 刷新策略有最终确认实现差异，则同步更新文档
- 验收：
  - 文档与实现不明显背离

## 13. Sprint 4 推荐实施顺序

建议按以下顺序执行：

1. 更新 worker 依赖和配置
2. 固定 workflow contracts 和 workflow id 规则
3. 实现 `EventIntakeWorkflow`
4. 实现 `EventReplayWorkflow`
5. 实现 `EventLifecycleWorkflow`
6. 实现 activities
7. 在 API 侧接入 Temporal dispatch
8. 实现 projection builder 和 repository upsert
9. 实现 outbox consumer
10. 接入真实 SSE
11. 补 workflow/projection/SSE 测试

原因：

- 先固定 contracts 和 ids，避免 API 与 worker 接口反复变化
- 先打通 workflow 主链，再处理 projection 和 SSE，排障更容易
- 若先做 SSE，再做 outbox/consumer，很容易返工事件模型

## 14. Sprint 4 合并门槛

Sprint 4 只有在以下条件全部满足时才能视为完成：

1. worker 可独立运行
2. intake/replay/lifecycle 三类 workflow 已可用
3. 写命令已真实接入 workflow
4. projection 能真实刷新
5. dashboard/workbench 查询改读 projection
6. SSE 路由已接入真实事件源
7. workflow 与 projection 关键测试已通过

## 15. Sprint 4 输出给 Sprint 5/6 的交接物

Sprint 4 结束时，必须明确交付给后续 Sprint：

- 稳定的 workflow 输入输出协议
- 稳定的 operation 进度与阶段模型
- 稳定的 outbox 事件结构
- 稳定的 dashboard/workbench projection 结构
- 稳定的 SSE 事件类型和消息格式

若以上交接物不完整：

- Sprint 5 的分析 activity 会持续返工
- Sprint 6 的前端 query key 和 SSE 处理会持续漂移
