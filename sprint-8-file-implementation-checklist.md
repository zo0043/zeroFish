# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> Sprint 8 逐文件实现清单  
> 版本：v1.0  
> 日期：2026-03-18

## 1. 文档目的

把 [sprint-backlog.md](/home/zo0043/github/zeroFish/sprint-backlog.md) 中 `Sprint 8` 的 Story 下钻到文件级，实现“测试、压测、staging 联调和 P0 验收可以直接按文件开工”。

本清单只覆盖：

- `S8-1` 数据库和 API 测试补齐
- `S8-2` Workflow 测试补齐
- `S8-3` 前端测试补齐
- `S8-4` staging 联调与验收

## 2. Sprint 8 目标

Sprint 8 结束时，仓库必须满足：

1. 数据库、API、workflow、前端四层测试矩阵基本齐备
2. 关键读写链路具备自动化回归保障
3. 关键 workflow 具备 replay 保护
4. 前端 dashboard/workbench/audit/operation 关键链路具备集成或 e2e 覆盖
5. staging 环境可跑通完整演示链路
6. 产出 P0 验收结论、已知风险和 P1 backlog

Sprint 8 不做：

- 大规模新功能开发
- 架构级重构
- 引入新的核心基础设施
- 扩展 P0 范围外能力

## 3. 当前基线约束

Sprint 8 默认建立在 Sprint 7 已完成的前提上：

- API 已具备真实 principal、RBAC、审计和审批流
- workflow 已能驱动 intake/replay/lifecycle
- projection 和 SSE 已稳定
- 前端 MVP 已可运行
- tracing 已有基础接入

Sprint 8 必须遵守：

1. 这一周以收敛和验证为主，不继续引入会扩大战线的新能力。
2. 测试优先覆盖关键路径，而不是追求表面覆盖率数字。
3. staging 验收必须尽量贴近真实使用路径，而不是只跑零散接口。
4. 所有已知问题必须被记录，不允许“口头知道但未落文档”。

## 4. 数据库测试文件清单

### 4.1 `services/api/tests/db/test_migrations.py`

- 动作：`更新`
- 对应 Story：`S8-1`
- 负责人泳道：`QA`
- 目的：
  - 把 Sprint 2 的迁移测试补全成稳定回归套件
- 最少新增场景：
  - 从空库升级到 head
  - 从 head 回滚到初始迁移
  - 再次升级到 head
  - 多次重复升级不报错
- 验收：
  - Alembic 迁移链可往返

### 4.2 `services/api/tests/db/test_schema_constraints.py`

- 动作：`更新`
- 对应 Story：`S8-1`
- 负责人泳道：`QA`
- 目的：
  - 补齐关键业务约束验证
- 最少新增场景：
  - 事件 slug 唯一性
  - 分支主分支唯一性
  - 群体反应唯一维度约束
  - 建议卡 review status 合法跳转约束
  - projection 主键或业务唯一性
- 验收：
  - 数据完整性规则被自动化保护

### 4.3 `services/api/tests/db/test_outbox_and_projection_tables.py`

- 动作：`新建`
- 对应 Story：`S8-1`
- 负责人泳道：`QA`
- 目的：
  - 验证 outbox 和 projection 的核心表行为
- 最少场景：
  - outbox 可写入并能按未发布状态查询
  - dashboard projection 可 upsert
  - workbench projection 可 upsert
  - projection 更新时间字段正确刷新
- 验收：
  - 异步读模型链路的持久化基础可回归

## 5. API 测试文件清单

### 5.1 `services/api/tests/api/test_events_api.py`

- 动作：`更新`
- 对应 Story：`S8-1`
- 负责人泳道：`QA`
- 最少新增场景：
  - 事件创建 `202` 语义
  - 事件详情权限边界
  - 时间线分页
  - 审计读取权限边界
  - 冻结/恢复状态机非法跳转拒绝
- 验收：
  - 事件主路径与权限规则可回归

### 5.2 `services/api/tests/api/test_branches_api.py`

- 动作：`更新`
- 对应 Story：`S8-1`
- 负责人泳道：`QA`
- 最少新增场景：
  - 同事件主分支切换
  - 概率非法值拒绝
  - 无权限用户修改分支被拒绝
- 验收：
  - 分支读写和权限边界稳定

### 5.3 `services/api/tests/api/test_operations_api.py`

- 动作：`更新`
- 对应 Story：`S8-1`
- 负责人泳道：`QA`
- 最少新增场景：
  - workspace 边界
  - cancel 仅允许指定状态
  - operation progress/stage 字段存在
- 验收：
  - 操作状态模型稳定

### 5.4 `services/api/tests/api/test_analysis_queries_api.py`

- 动作：`更新`
- 对应 Story：`S8-1`
- 负责人泳道：`QA`
- 最少新增场景：
  - workbench 响应结构完整
  - group reactions 至少覆盖多个群体
  - pricing state 字段完整
  - market impacts 包含资产层字段
  - advice 包含 trigger 和 invalidation 条件
- 验收：
  - workbench 查询结构稳定

### 5.5 `services/api/tests/api/test_advice_review.py`

- 动作：`更新`
- 对应 Story：`S8-1`
- 负责人泳道：`QA`
- 最少新增场景：
  - approve/reject 幂等和非法状态跳转
  - 审批后 review status 变化
  - 审批事件写 outbox
- 验收：
  - 审批流具备完整自动化保障

## 6. Workflow 测试文件清单

### 6.1 `services/workflow-worker/tests/test_event_intake_workflow.py`

- 动作：`更新`
- 对应 Story：`S8-2`
- 负责人泳道：`QA`
- 最少新增场景：
  - 首轮 intake 生成版本、分支、baseline、analysis 摘要
  - activity 失败后的失败路径
  - operation 标记成功或失败
- 验收：
  - intake 主链路覆盖关键状态迁移

### 6.2 `services/workflow-worker/tests/test_event_replay_workflow.py`

- 动作：`更新`
- 对应 Story：`S8-2`
- 负责人泳道：`QA`
- 最少新增场景：
  - replay 生成新版本
  - replay 更新 projection
  - replay 失败时 operation 失败
- 验收：
  - replay 路径稳定可回归

### 6.3 `services/workflow-worker/tests/test_event_lifecycle_workflow.py`

- 动作：`更新`
- 对应 Story：`S8-2`
- 负责人泳道：`QA`
- 最少新增场景：
  - `add_evidence` signal 后触发新的处理链
  - `freeze_event` / `resume_event` 正确改状态
  - query 返回正确 lifecycle 状态
- 验收：
  - 长生命周期 workflow 可回归

### 6.4 `services/workflow-worker/tests/test_workflow_replay.py`

- 动作：`新建`
- 对应 Story：`S8-2`
- 负责人泳道：`QA`
- 目的：
  - 建立 replay safety 测试
- 至少覆盖：
  - `EventIntakeWorkflow`
  - `EventReplayWorkflow`
- 验收：
  - workflow 变更不会轻易破坏历史执行兼容性

### 6.5 `services/workflow-worker/tests/test_activity_contracts.py`

- 动作：`新建`
- 对应 Story：`S8-2`
- 负责人泳道：`QA`
- 目的：
  - 验证 activity 输入输出结构稳定
- 最少覆盖：
  - group state
  - group reaction
  - pricing
  - market impacts
  - advice
- 验收：
  - activity 契约变化有测试保护

## 7. 前端测试文件清单

### 7.1 `apps/web/src/server/dal/events/get-events-list.test.ts`

- 动作：`新建或更新`
- 对应 Story：`S8-3`
- 负责人泳道：`QA`, `FE`
- 最少场景：
  - 会话存在时可正常返回列表 DTO
  - 无会话时抛出正确错误或返回正确处理
- 验收：
  - DAL 安全边界可回归

### 7.2 `apps/web/src/server/dal/events/get-event-audit.test.ts`

- 动作：`新建`
- 对应 Story：`S8-3`
- 负责人泳道：`QA`, `FE`
- 最少场景：
  - 有审计权限用户可取到 DTO
  - 无权限时正确失败
- 验收：
  - 审计页数据入口受权限保护

### 7.3 `apps/web/src/server/dal/operations/get-operation-detail.test.ts`

- 动作：`新建`
- 对应 Story：`S8-3`
- 负责人泳道：`QA`, `FE`
- 最少场景：
  - 正常返回 operation DTO
  - 非法 workspace 或越权失败
- 验收：
  - 操作页数据入口稳定

### 7.4 `apps/web/src/hooks/use-event-stream.test.ts`

- 动作：`更新`
- 对应 Story：`S8-3`
- 负责人泳道：`QA`, `FE`
- 最少新增场景：
  - 收到 `advice.review.changed` 时刷新建议相关查询
  - 收到 `event.status.changed` 时刷新 dashboard
- 验收：
  - 事件流刷新逻辑完整

### 7.5 `apps/web/src/hooks/use-operation-stream.test.ts`

- 动作：`更新`
- 对应 Story：`S8-3`
- 负责人泳道：`QA`, `FE`
- 最少新增场景：
  - operation 完成后 store 清理或状态收敛正确
- 验收：
  - 操作流状态收敛逻辑稳定

### 7.6 `apps/web/e2e/events-workbench.spec.ts`

- 动作：`更新`
- 对应 Story：`S8-3`
- 负责人泳道：`QA`
- 最少新增场景：
  - 从事件列表进入 workbench 并看到核心模块
  - workbench 有群体矩阵、定价状态、热力图、建议卡
- 验收：
  - 核心展示路径已端到端覆盖

### 7.7 `apps/web/e2e/advice-approval.spec.ts`

- 动作：`更新`
- 对应 Story：`S8-3`
- 负责人泳道：`QA`
- 最少新增场景：
  - 审批成功后 UI 状态变化
  - 无权限用户无法审批
- 验收：
  - 审批路径已端到端覆盖

### 7.8 `apps/web/e2e/audit-and-operation.spec.ts`

- 动作：`新建`
- 对应 Story：`S8-3`
- 负责人泳道：`QA`
- 最少场景：
  - 打开 operation 页查看进度
  - 打开事件 audit 页查看版本与审计记录
- 验收：
  - 审计和操作页链路已端到端覆盖

## 8. 压测与联调脚本文件清单

### 8.1 `scripts/load/api-smoke.sh`

- 动作：`新建`
- 对应 Story：`S8-4`
- 负责人泳道：`Platform`
- 目的：
  - 快速做 API 烟雾压测
- 至少覆盖：
  - `/healthz`
  - `/api/v1/events`
  - `/api/v1/events/{id}/dashboard`
  - `/api/v1/events/{id}/workbench`
- 验收：
  - staging 前能做最小性能冒烟

### 8.2 `scripts/load/workbench-read.sh`

- 动作：`新建`
- 对应 Story：`S8-4`
- 负责人泳道：`Platform`
- 目的：
  - 验证 workbench projection 查询负载
- 验收：
  - workbench 关键读路径有最小压测脚本

### 8.3 `scripts/e2e/demo-flow.md`

- 动作：`新建`
- 对应 Story：`S8-4`
- 负责人泳道：`QA`, `Platform`
- 目的：
  - 固定 staging 演示步骤
- 必须覆盖：
  1. 创建事件
  2. 等待 intake 完成
  3. 查看 dashboard
  4. 查看 workbench
  5. 附加证据并触发 replay
  6. 查看 operation 进度
  7. 审批建议
  8. 查看 audit
- 验收：
  - 演示步骤可重复执行

### 8.4 `scripts/e2e/demo-checklist.md`

- 动作：`新建`
- 对应 Story：`S8-4`
- 负责人泳道：`QA`
- 目的：
  - 演示过程中逐项勾选检查点
- 验收：
  - staging 验收不依赖口头记忆

## 9. staging 与发布配置文件清单

### 9.1 `infra/docker/docker-compose.staging.yml`

- 动作：`新建或更新`
- 对应 Story：`S8-4`
- 负责人泳道：`Platform`
- 目的：
  - 提供 staging 级本地/预发布编排参考
- 当前阶段：
  - 可是简化版，但必须能承载 API、worker、web 和核心依赖
- 验收：
  - staging 依赖关系有固定配置基线

### 9.2 `infra/README.md`

- 动作：`新建或更新`
- 对应 Story：`S8-4`
- 负责人泳道：`Platform`
- 目的：
  - 说明 staging 部署与验证步骤
- 验收：
  - 平台和 QA 对 staging 启动方式有统一认知

## 10. 验收与收尾文档文件清单

### 10.1 `p0-acceptance-report.md`

- 动作：`新建`
- 对应 Story：`S8-4`
- 负责人泳道：`QA`, `Platform`
- 目的：
  - 汇总 P0 验收结果
- 必须包含：
  - 已完成能力
  - 未完成能力
  - 演示结果
  - 已知问题
  - 风险结论
- 验收：
  - P0 是否达标有明确书面结论

### 10.2 `p1-backlog.md`

- 动作：`新建`
- 对应 Story：`S8-4`
- 负责人泳道：`Product`, `Tech Lead`
- 目的：
  - 承接 P0 之外事项
- 至少包含：
  - 历史事件学习框架
  - 深度反事实实验
  - 跨事件不变量发现
  - 动态校准与偏差学习
  - 组合风险映射增强
- 验收：
  - P0 结束后不会继续把 P1 需求塞回 P0 范围

### 10.3 `known-issues.md`

- 动作：`新建`
- 对应 Story：`S8-4`
- 负责人泳道：`QA`
- 目的：
  - 固化已知问题和规避方式
- 验收：
  - staging 评审时所有已知问题都有记录

## 11. CI 与质量门禁文件清单

### 11.1 `.github/workflows/ci.yml`

- 动作：`更新`
- 对应 Story：`S8-1`, `S8-2`, `S8-3`
- 负责人泳道：`QA`, `Platform`
- 目的：
  - 扩展 CI 覆盖范围
- 至少新增步骤：
  - 数据库测试
  - workflow 测试
  - 前端测试
  - e2e smoke 或可替代检查
- 验收：
  - 合并前能自动发现主要回归

### 11.2 `justfile`

- 动作：`更新`
- 对应 Story：`S8-1` 到 `S8-4`
- 负责人泳道：`Platform`
- 目的：
  - 增加统一测试和联调命令
- 最少新增：
  - `test-db`
  - `test-api`
  - `test-worker`
  - `test-web`
  - `test-e2e`
  - `staging-up`
  - `staging-smoke`
- 验收：
  - Sprint 8 常用操作有统一入口

## 12. 文档同步文件

### 12.1 `weekly-implementation-plan.md`

- 动作：`按需更新`
- 对应 Story：`S8-4`
- 负责人泳道：`Tech Lead`
- 目的：
  - 若 Sprint 实际落地节奏与原计划存在关键偏差，更新状态说明
- 验收：
  - 总计划文档不失真

### 12.2 `sprint-backlog.md`

- 动作：`按需更新`
- 对应 Story：`S8-4`
- 负责人泳道：`Tech Lead`
- 目的：
  - 标记完成情况和遗留项
- 验收：
  - backlog 与实际交付状态一致

### 12.3 `lane-execution-checklist.md`

- 动作：`按需更新`
- 对应 Story：`S8-4`
- 负责人泳道：`Tech Lead`
- 目的：
  - 标记各泳道最终输出结果
- 验收：
  - 按泳道复盘时有统一文档

## 13. Sprint 8 推荐实施顺序

建议按以下顺序执行：

1. 先补数据库和 API 测试
2. 再补 workflow 测试和 replay 测试
3. 再补前端 DAL、hooks、e2e 测试
4. 然后补压测与 staging 脚本
5. 最后跑 staging 联调并输出验收文档

原因：

- 先有自动化回归，staging 联调才不会被重复低级问题打断
- replay 和 e2e 测试越早补，越容易发现系统级问题
- 验收文档必须基于实际运行结果，而不是先写模板

## 14. Sprint 8 合并门槛

Sprint 8 只有在以下条件全部满足时才能视为完成：

1. 数据库测试通过
2. API 测试通过
3. workflow 测试通过
4. 前端关键测试通过
5. staging 演示链路跑通
6. `p0-acceptance-report.md` 已产出
7. `known-issues.md` 和 `p1-backlog.md` 已产出

## 15. Sprint 8 最终输出物

Sprint 8 结束时，项目必须至少产出以下文件或成果：

- 完整的四层测试矩阵
- staging 联调脚本和清单
- P0 验收报告
- 已知问题清单
- P1 backlog

## 16. P0 收口标准

P0 只有在以下条件全部满足时才可视为“可评审、可演示、可继续迭代”：

1. 事件创建、证据附加、重评估、审批、审计主链路全部可运行
2. dashboard 和 workbench 均读取 projection
3. workbench 可展示群体矩阵、定价状态、热力图、建议卡
4. 权限、审计、trace 已形成基础治理闭环
5. 自动化测试和 staging 联调已验证关键路径
