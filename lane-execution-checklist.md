# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> 按泳道执行清单  
> 版本：v1.0  
> 日期：2026-03-18

## 1. 文档目的

把 [weekly-implementation-plan.md](/home/zo0043/github/zeroFish/weekly-implementation-plan.md) 和 [sprint-backlog.md](/home/zo0043/github/zeroFish/sprint-backlog.md) 按执行泳道重新整理，方便团队按角色并行推进。

默认泳道：

- `Platform`
- `Data`
- `BE-API`
- `BE-Workflow`
- `FE`
- `QA`

## 2. 使用规则

- 每个泳道只关注自己本 Sprint 的交付物
- 交付物完成后，必须把输出物交给下游泳道
- 若上游输出未完成，下游不得用 mock 长期代替
- 每个泳道必须维护自己的阻塞项清单

## 3. Platform 泳道

### Sprint 1

- 建单仓目录骨架
- 建根级任务入口
- 建 `.env.example`
- 建本地 `docker compose`
- 拉起 `postgres / redis / temporal / temporal-ui / minio`
- 交付给：
  - `BE-API`
  - `BE-Workflow`
  - `FE`

### Sprint 2

- 配合 `Data` 固定数据库连接、迁移环境和初始化脚本
- 确保本地和 CI 都能执行迁移
- 交付给：
  - `Data`
  - `QA`

### Sprint 3

- 配合 `BE-API` 固定环境变量和部署约定
- 为后续 worker 和 SSE 提前预留运行参数

### Sprint 4

- 配合 `BE-Workflow` 启动 workflow worker
- 支持 Temporal 命名空间、worker 配置和本地可观测性基础
- 交付给：
  - `BE-Workflow`

### Sprint 5

- 配合分析引擎落地对象存储、配置注入和运行时参数

### Sprint 6

- 配合 `FE` 提供开发代理、环境变量、前后端联调环境

### Sprint 7

- 接 OIDC/OAuth2
- 配合接入 OpenTelemetry
- 打通 API、workflow、consumer、前端的 trace 基线

### Sprint 8

- 部署 staging
- 运行完整联调环境
- 汇总验收环境配置

### Platform 输出物

- 本地与 staging 基础设施
- 环境变量标准
- OIDC 接入配置
- OTel 接入基线

## 4. Data 泳道

### Sprint 1

- 不做大规模建模
- 参与数据边界澄清和 schema 预研

### Sprint 2

- 冻结 P0 数据模型
- 编写第二版 Alembic 迁移
- 落所有 P0 核心表
- 落 projection 表
- 落 outbox 表
- 编写 8 类群体模板 seed
- 交付给：
  - `BE-API`
  - `BE-Workflow`
  - `QA`

### Sprint 3

- 支持 `BE-API` 校验 repository 使用方式
- 支持证据、分支、事件控制接口落库设计

### Sprint 4

- 配合 `BE-Workflow` 调整 workflow 需要的事实表读写接口
- 固定 outbox 事件类型和 projection 字段

### Sprint 5

- 重点负责：
  - 群体模板执行化
  - 群体状态快照
  - 基线数据输入
  - 分析字段口径统一
- 交付给：
  - `BE-Workflow`
  - `FE`

### Sprint 6

- 配合 `FE` 校验 DTO 口径和字段命名

### Sprint 7

- 配合 `BE-API` 和 `QA` 确认审计和权限相关数据边界

### Sprint 8

- 配合做数据一致性和历史版本核验

### Data 输出物

- Alembic 迁移
- ORM 数据结构口径
- seed 数据
- projection 字段定义
- 分析输出字段口径

## 5. BE-API 泳道

### Sprint 1

- 接 OpenAPI 生成链路
- 补 API 测试基线
- 预拆应用层目录

### Sprint 2

- 为新增表补 ORM
- 建 repository 基础层
- 对齐数据库规则和约束

### Sprint 3

- 核心主战场
- 必须完成：
  - 应用层按领域拆分
  - `POST /events`
  - `GET /events`
  - `GET /events/{id}`
  - `GET /events/{id}/versions`
  - `GET /events/{id}/timeline`
  - `GET /operations/{id}`
  - `POST /events/{id}/evidence`
  - `GET/POST/PATCH branches`
  - `POST /events/{id}/re-evaluate`
  - `POST /events/{id}/freeze`
  - `POST /events/{id}/resume`
  - `POST /operations/{id}/cancel`
- 交付给：
  - `BE-Workflow`
  - `FE`
  - `QA`

### Sprint 4

- 配合 `BE-Workflow` 把命令入口接到 workflow
- 清理同步伪异步逻辑
- 改 `dashboard/workbench` 查询为 projection 读取

### Sprint 5

- 配合分析引擎接口出参稳定化
- 固定 `group-reactions / pricing-state / market-impacts / advice` 的 API 协议

### Sprint 6

- 配合前端联调
- 修复 DTO、分页、筛选、错误码和权限边界问题

### Sprint 7

- 实现 RBAC 与 workspace 强校验
- 实现 Advice 审批和拒绝
- 把关键命令都纳入审计

### Sprint 8

- 配合 `QA` 补权限、幂等、状态机、分页和合同测试

### BE-API 输出物

- 核心领域 API
- 查询/命令分离的应用层
- 审批与权限逻辑
- API 合同稳定版本

## 6. BE-Workflow 泳道

### Sprint 1

- 暂不做大量编码
- 参与 worker 运行方式和目录设计

### Sprint 2

- 参与 outbox、projection、analysis 表口径确认

### Sprint 3

- 提前定义 workflow 输入输出类型
- 准备 activity 接口

### Sprint 4

- 核心主战场
- 必须完成：
  - worker 初始化
  - `EventIntakeWorkflow`
  - `EventReplayWorkflow`
  - `EventLifecycleWorkflow`
  - 第一批 activities
  - outbox consumer
  - projection updater
  - SSE publisher
- 交付给：
  - `FE`
  - `QA`

### Sprint 5

- 第二核心主战场
- 必须完成：
  - `GroupReactionActivity`
  - `PricingAssessmentActivity`
  - `MarketImpactMappingActivity`
  - `GenerateAdviceDraftsActivity`
  - 分析结果写 projection
- 交付给：
  - `FE`
  - `BE-API`

### Sprint 6

- 配合前端排查 workbench 数据刷新、SSE 事件次序和 projection 延迟

### Sprint 7

- 配合接入 trace 和关键命令审计

### Sprint 8

- 补 replay test、workflow test、signal/query/update test

### BE-Workflow 输出物

- durable workflows
- activities
- outbox consumer
- projections
- SSE 事件源

## 7. FE 泳道

### Sprint 1

- 初始化 `apps/web`
- 建目录规范
- 建基础 layout 和错误页

### Sprint 2

- 等待后端稳定数据模型
- 预建页面骨架和基础组件目录

### Sprint 3

- 对接前端合同生成产物
- 做列表页和详情页的最小路由骨架
- 不提前深做 workbench 交互

### Sprint 4

- 对接 projection DTO
- 准备 SSE 客户端抽象和 query invalidation 策略

### Sprint 5

- 对接真实 workbench 数据结构
- 校验：
  - 分支树摘要
  - 群体矩阵摘要
  - 定价状态摘要
  - 热力图摘要
  - 建议摘要

### Sprint 6

- 核心主战场
- 必须完成：
  - `/events`
  - `/events/[eventId]`
  - `/events/[eventId]/workbench`
  - `/events/[eventId]/audit`
  - `/audit/operations/[operationId]`
  - Server DAL
  - SSE 前端接入
- 交付给：
  - `QA`
  - 业务评审方

### Sprint 7

- 配合 OIDC 会话接入和权限展示
- 调整审批动作、越权提示、审计可见性

### Sprint 8

- 补前端集成测试
- 配合 staging 联调和体验修正

### FE 输出物

- 事件列表页
- 事件首页
- 工作台 MVP
- 审计页
- 操作页
- SSE 前端刷新机制

## 8. QA 泳道

### Sprint 1

- 建测试基线和 CI 门禁

### Sprint 2

- 核心关注：
  - 迁移升级/回滚
  - 约束测试
  - seed 幂等
  - 索引存在性

### Sprint 3

- 核心关注：
  - 事件创建幂等测试
  - 证据接入测试
  - 分支冲突测试
  - 状态机测试
  - 操作查询测试

### Sprint 4

- 核心关注：
  - intake workflow 单测
  - replay workflow 单测
  - lifecycle signal/query 测试
  - projection 刷新测试
  - SSE 输出测试

### Sprint 5

- 核心关注：
  - group reaction 结构化输出
  - pricing state 分类
  - market impact 完整性
  - advice 必填字段

### Sprint 6

- 核心关注：
  - DAL 安全测试
  - query invalidation 测试
  - SSE 集成测试
  - 页面联调回归

### Sprint 7

- 核心关注：
  - RBAC 测试
  - workspace 越权测试
  - Advice 审批权限测试
  - 审计完整性测试

### Sprint 8

- 核心主战场
- 必须完成：
  - API 测试矩阵补齐
  - workflow 测试矩阵补齐
  - 前端测试矩阵补齐
  - staging 验收脚本

### QA 输出物

- 自动化测试集
- 回归测试清单
- staging 验收脚本
- P0 验收报告

## 9. 跨泳道交接规则

### Data -> BE-API

必须交付：

- 最新 schema 定义
- ORM 字段口径
- 约束与索引说明

### Data -> BE-Workflow

必须交付：

- 分析表结构
- projection 字段定义
- 群体模板和快照字段口径

### BE-API -> BE-Workflow

必须交付：

- 命令接口输入输出
- operation 状态模型
- 事件状态机规则

### BE-Workflow -> FE

必须交付：

- projection DTO
- SSE 事件类型
- operation 进度事件模型

### FE -> QA

必须交付：

- 关键页面清单
- query key 清单
- SSE 交互清单

### Platform -> 全部泳道

必须交付：

- 本地环境
- staging 环境
- 认证和遥测接入方式

## 10. 当前最关键的阻塞判断

以下阻塞一旦发生，必须优先处理：

1. `Sprint 2` 结束时 projection/outbox 未落库
2. `Sprint 3` 结束时核心 API 仍依赖 placeholder
3. `Sprint 4` 结束时 workflow 未接管长任务
4. `Sprint 5` 结束时 workbench 仍无真实分析数据
5. `Sprint 6` 结束时前端仍主要依赖 mock
6. `Sprint 7` 结束时权限和审计未闭环

## 11. 推荐晨会检查项

每个泳道晨会建议只回答 3 个问题：

1. 昨天交付了什么输出物
2. 今天要交付给哪个下游泳道什么内容
3. 当前最大的阻塞是什么

## 12. P0 结束时每个泳道应产出的最终结果

- `Platform`
  - staging 可运行环境
  - OIDC 和 OTel 接入
- `Data`
  - 完整 P0 事实模型
  - 群体模板与分析字段口径
- `BE-API`
  - 稳定的领域 API
  - 审批与权限逻辑
- `BE-Workflow`
  - durable workflow
  - projection
  - SSE
- `FE`
  - 可演示的 dashboard 和 workbench
- `QA`
  - 自动化测试矩阵
  - staging 验收报告
