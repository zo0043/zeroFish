# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> Sprint 6 逐文件实现清单  
> 版本：v1.0  
> 日期：2026-03-18

## 1. 文档目的

把 [sprint-backlog.md](/home/zo0043/github/zeroFish/sprint-backlog.md) 中 `Sprint 6` 的 Story 下钻到文件级，实现“前端 MVP 可以直接按文件开工”。

本清单只覆盖：

- `S6-1` 页面路由与布局
- `S6-2` Server DAL
- `S6-3` Dashboard 页面
- `S6-4` Workbench 页面
- `S6-5` 审计页与操作页
- `S6-6` SSE 前端接入

## 2. Sprint 6 目标

Sprint 6 结束时，仓库必须满足：

1. 前端具备事件列表页
2. 前端具备事件首页
3. 前端具备 workbench MVP
4. 前端具备审计页和操作页
5. 前端已经通过 DAL 消费后端真实 projection 和查询接口
6. 前端已经接入 SSE 并按 query key 精确失效
7. Sprint 7 可以在此基础上接认证、权限与审批，而不需要重做页面结构

Sprint 6 不做：

- 复杂视觉打磨
- 高级实验工作台
- 完整权限 UI
- 多组合风险页
- 深度图谱编辑器

## 3. 当前基线约束

Sprint 6 默认建立在 Sprint 5 已完成的前提上：

- `apps/web` 已初始化
- 合同生成链路已存在
- API 已能返回 `dashboard / workbench / analysis / audit / operation` 真实数据
- projection 和 SSE 事件类型已稳定

Sprint 6 必须遵守：

1. 页面数据优先通过 Server Component + DAL 获取，不从 Server Component 走 Route Handler。
2. 客户端组件只接最小必要 props，不直接持有敏感对象。
3. `query key` 必须单点定义，不允许散落硬编码。
4. 服务端事实数据不进长期 client store。
5. SSE 只负责精确失效和短暂操作状态，不负责承载事实源。

## 4. 目标目录结构

Sprint 6 结束后，`apps/web/src` 至少应包含：

```text
app/
  events/
    page.tsx
    [eventId]/
      page.tsx
      workbench/page.tsx
      audit/page.tsx
  audit/
    operations/[operationId]/page.tsx
components/
  event/
  branch/
  group/
  market/
  risk/
  audit/
  shared/
server/
  dal/
  clients/
  dto/
hooks/
stores/
lib/
  query-keys.ts
  sse/
```

## 5. 路由与页面文件清单

### 5.1 `apps/web/src/app/events/page.tsx`

- 动作：`新建或实现`
- 对应 Story：`S6-1`, `S6-3`
- 负责人泳道：`FE`
- 目的：
  - 事件列表页
- 页面必须包含：
  - 事件列表
  - 状态筛选
  - 事件类型筛选
  - 搜索输入
  - 跳转事件详情
- 数据来源：
  - `server/dal/events/get-events-list.ts`
- 验收：
  - 可浏览当前 workspace 的事件列表

### 5.2 `apps/web/src/app/events/[eventId]/page.tsx`

- 动作：`新建或实现`
- 对应 Story：`S6-1`, `S6-3`
- 负责人泳道：`FE`
- 目的：
  - 事件首页
- 页面必须包含：
  - 事件头部
  - 当前状态
  - 主分支摘要
  - 基线摘要
  - 最新证据摘要
  - 最新变更摘要
- 数据来源：
  - `server/dal/events/get-event-dashboard.ts`
- 验收：
  - 首页完全基于 `dashboard projection`

### 5.3 `apps/web/src/app/events/[eventId]/workbench/page.tsx`

- 动作：`新建或实现`
- 对应 Story：`S6-1`, `S6-4`
- 负责人泳道：`FE`
- 目的：
  - 推演工作台首页
- 页面必须包含：
  - 分支树区域
  - 群体矩阵区域
  - 定价状态卡
  - 热力图区域
  - 建议抽屉或建议面板
- 数据来源：
  - `server/dal/events/get-event-workbench.ts`
- 当前阶段：
  - 首屏通过 Server Component 获取数据
  - 高频交互通过 Client Component 承载
- 验收：
  - 用户可完整查看 workbench 摘要

### 5.4 `apps/web/src/app/events/[eventId]/audit/page.tsx`

- 动作：`新建或实现`
- 对应 Story：`S6-1`, `S6-5`
- 负责人泳道：`FE`
- 目的：
  - 事件审计页
- 页面必须包含：
  - 版本列表
  - 状态迁移记录
  - 审计动作列表
- 数据来源：
  - `server/dal/events/get-event-audit.ts`
- 验收：
  - 可回看事件版本和关键操作

### 5.5 `apps/web/src/app/audit/operations/[operationId]/page.tsx`

- 动作：`新建或实现`
- 对应 Story：`S6-1`, `S6-5`
- 负责人泳道：`FE`
- 目的：
  - 操作详情页
- 页面必须包含：
  - operation 状态
  - stage
  - progress
  - error code / error message
  - 关联 event 链接
- 数据来源：
  - `server/dal/operations/get-operation-detail.ts`
- 验收：
  - 可追踪一次异步分析操作

### 5.6 `apps/web/src/app/layout.tsx`

- 动作：`更新`
- 对应 Story：`S6-1`
- 负责人泳道：`FE`
- 目的：
  - 补齐全局 providers 和导航壳层
- 至少接入：
  - Query Provider
  - 全局样式
  - 顶层错误边界支持
- 验收：
  - 所有页面共享统一壳层

## 6. Server DAL 文件清单

### 6.1 `apps/web/src/server/clients/api-client.ts`

- 动作：`新建`
- 对应 Story：`S6-2`
- 负责人泳道：`FE`
- 目的：
  - 统一服务端调用后端 API 的客户端
- 至少实现：
  - `get`
  - `post`
  - `patch`
  - 错误转换
  - headers/cookies 透传策略
- 验收：
  - 各个 DAL 不重复造 HTTP 调用逻辑

### 6.2 `apps/web/src/server/dal/events/get-events-list.ts`

- 动作：`新建`
- 对应 Story：`S6-2`, `S6-3`
- 负责人泳道：`FE`
- 目的：
  - 拉取事件列表页所需 DTO
- 必须负责：
  - 会话校验
  - query 参数透传
  - DTO 裁剪
- 验收：
  - 页面不直接调用后端原始对象

### 6.3 `apps/web/src/server/dal/events/get-event-dashboard.ts`

- 动作：`新建`
- 对应 Story：`S6-2`, `S6-3`
- 负责人泳道：`FE`
- 目的：
  - 拉取事件首页所需 DTO
- 验收：
  - Dashboard 数据入口统一

### 6.4 `apps/web/src/server/dal/events/get-event-workbench.ts`

- 动作：`新建`
- 对应 Story：`S6-2`, `S6-4`
- 负责人泳道：`FE`
- 目的：
  - 拉取 workbench 首屏 DTO
- 必须支持：
  - `eventId`
  - `versionId`
  - `branchId`
  - `horizon`
- 验收：
  - workbench 页面只有一个服务端主入口

### 6.5 `apps/web/src/server/dal/events/get-event-audit.ts`

- 动作：`新建`
- 对应 Story：`S6-2`, `S6-5`
- 负责人泳道：`FE`
- 目的：
  - 拉取审计页所需 DTO
- 验收：
  - 审计页读取逻辑独立

### 6.6 `apps/web/src/server/dal/operations/get-operation-detail.ts`

- 动作：`新建`
- 对应 Story：`S6-2`, `S6-5`
- 负责人泳道：`FE`
- 目的：
  - 拉取操作详情页数据
- 验收：
  - 操作页不自行拼 query 参数和 DTO

### 6.7 `apps/web/src/server/dto/events.ts`

- 动作：`新建`
- 对应 Story：`S6-2`, `S6-3`, `S6-4`, `S6-5`
- 负责人泳道：`FE`
- 目的：
  - 定义服务端裁剪后的安全 DTO
- 至少定义：
  - `EventListPageDTO`
  - `EventDashboardPageDTO`
  - `EventWorkbenchPageDTO`
  - `EventAuditPageDTO`
- 验收：
  - 页面 props 使用安全 DTO，而不是后端原始响应散用

### 6.8 `apps/web/src/server/dto/operations.ts`

- 动作：`新建`
- 对应 Story：`S6-2`, `S6-5`
- 负责人泳道：`FE`
- 目的：
  - 定义操作页 DTO
- 验收：
  - 操作页 props 结构稳定

## 7. Query Key 与 Store 文件清单

### 7.1 `apps/web/src/lib/query-keys.ts`

- 动作：`新建`
- 对应 Story：`S6-2`, `S6-4`, `S6-5`, `S6-6`
- 负责人泳道：`FE`
- 目的：
  - 单点定义所有 query key
- 至少定义：
  - `eventDashboardKey(eventId)`
  - `eventWorkbenchKey(eventId, versionId)`
  - `eventAuditKey(eventId)`
  - `eventAdviceKey(eventId, outputMode)`
  - `operationDetailKey(operationId)`
- 验收：
  - 不再有硬编码 query key 到处散落

### 7.2 `apps/web/src/stores/ui-workbench-store.ts`

- 动作：`新建`
- 对应 Story：`S6-4`
- 负责人泳道：`FE`
- 目的：
  - 管理 workbench UI 状态
- 最少字段：
  - `selectedBranchId`
  - `selectedHorizon`
  - `groupFilter`
  - `heatmapAssetClass`
  - `rightPanelMode`
- 验收：
  - 仅保存 UI 状态，不保存服务端事实数据

### 7.3 `apps/web/src/stores/operation-store.ts`

- 动作：`新建`
- 对应 Story：`S6-5`, `S6-6`
- 负责人泳道：`FE`
- 目的：
  - 保存短暂 operation 进度态
- 最少字段：
  - `byOperationId`
  - `lastSeenEventId`
- 验收：
  - operation 进度更新不污染长期业务状态

## 8. 组件文件清单

### 8.1 `apps/web/src/components/event/EventListServer.tsx`

- 动作：`新建`
- 对应 Story：`S6-3`
- 负责人泳道：`FE`
- 目的：
  - 渲染事件列表
- 验收：
  - 列表展示和分页区域可复用

### 8.2 `apps/web/src/components/event/EventHeaderServer.tsx`

- 动作：`新建`
- 对应 Story：`S6-3`
- 负责人泳道：`FE`
- 目的：
  - 渲染事件头部和主状态信息
- 验收：
  - 事件首页头部稳定复用

### 8.3 `apps/web/src/components/event/BaselineCardServer.tsx`

- 动作：`新建`
- 对应 Story：`S6-3`
- 负责人泳道：`FE`
- 目的：
  - 展示基线摘要
- 验收：
  - 首页可独立展示基线卡片

### 8.4 `apps/web/src/components/event/PrimaryBranchCardServer.tsx`

- 动作：`新建`
- 对应 Story：`S6-3`
- 负责人泳道：`FE`
- 目的：
  - 展示主分支名称、概率和置信度
- 验收：
  - 首页主分支信息可单独复用

### 8.5 `apps/web/src/components/event/EvidenceTickerClient.tsx`

- 动作：`新建`
- 对应 Story：`S6-3`
- 负责人泳道：`FE`
- 目的：
  - 展示最新证据滚动摘要
- 当前阶段：
  - 允许先做轻量列表，不做复杂动效
- 验收：
  - 首页有最新证据展示区域

### 8.6 `apps/web/src/components/branch/BranchTreeClient.tsx`

- 动作：`新建`
- 对应 Story：`S6-4`
- 负责人泳道：`FE`
- 目的：
  - 展示分支树和当前选中分支
- 当前阶段：
  - P0 可先做查看与选中，不做复杂拖拽编辑
- 验收：
  - 用户能切换分支查看摘要

### 8.7 `apps/web/src/components/group/GroupReactionMatrixClient.tsx`

- 动作：`新建`
- 对应 Story：`S6-4`
- 负责人泳道：`FE`
- 目的：
  - 展示群体反应矩阵
- 最少展示：
  - 群体名称
  - stance
  - confidence
  - forced action probability
  - reaction window
- 验收：
  - workbench 核心差异化能力可视化

### 8.8 `apps/web/src/components/market/PricingStateCardClient.tsx`

- 动作：`新建`
- 对应 Story：`S6-4`
- 负责人泳道：`FE`
- 目的：
  - 展示定价状态卡
- 验收：
  - workbench 可清晰展示 `unpriced/partially_priced/priced/overpriced`

### 8.9 `apps/web/src/components/market/MarketHeatmapClient.tsx`

- 动作：`新建`
- 对应 Story：`S6-4`
- 负责人泳道：`FE`
- 目的：
  - 展示资产热力图
- 最少维度：
  - asset class
  - direction
  - intensity
  - horizon
- 验收：
  - 市场影响可视化可用

### 8.10 `apps/web/src/components/risk/AdviceDrawerClient.tsx`

- 动作：`新建`
- 对应 Story：`S6-4`
- 负责人泳道：`FE`
- 目的：
  - 展示建议卡列表和单条建议详情
- 最少展示：
  - advice type
  - thesis
  - trigger conditions
  - invalidation conditions
  - major risks
- 验收：
  - workbench 可查看决策建议摘要

### 8.11 `apps/web/src/components/audit/EventAuditTimelineServer.tsx`

- 动作：`新建`
- 对应 Story：`S6-5`
- 负责人泳道：`FE`
- 目的：
  - 渲染事件版本和审计列表
- 验收：
  - 审计页可读性达到可评审水平

### 8.12 `apps/web/src/components/audit/OperationStatusCardClient.tsx`

- 动作：`新建`
- 对应 Story：`S6-5`
- 负责人泳道：`FE`
- 目的：
  - 渲染 operation 的状态、阶段、进度、错误
- 验收：
  - 操作页可清晰解释任务当前状态

## 9. SSE 与 Hook 文件清单

### 9.1 `apps/web/src/lib/sse/event-stream.ts`

- 动作：`新建`
- 对应 Story：`S6-6`
- 负责人泳道：`FE`
- 目的：
  - 封装事件流订阅
- 验收：
  - `useEventStream` 不直接拼底层 EventSource 细节

### 9.2 `apps/web/src/lib/sse/operation-stream.ts`

- 动作：`新建`
- 对应 Story：`S6-6`
- 负责人泳道：`FE`
- 目的：
  - 封装操作流订阅
- 验收：
  - `useOperationStream` 不重复造底层逻辑

### 9.3 `apps/web/src/hooks/use-event-stream.ts`

- 动作：`新建`
- 对应 Story：`S6-6`
- 负责人泳道：`FE`
- 目的：
  - 订阅事件流并按事件类型失效 query
- 必须处理：
  - `event.version.created`
  - `event.status.changed`
  - `branch.updated`
  - `pricing.assessment.created`
  - `advice.review.changed`
- 验收：
  - 页面不刷新即可同步最新状态

### 9.4 `apps/web/src/hooks/use-operation-stream.ts`

- 动作：`新建`
- 对应 Story：`S6-6`
- 负责人泳道：`FE`
- 目的：
  - 订阅操作流并更新短暂 operation store
- 必须处理：
  - `operation.progress`
  - `operation.completed`
- 验收：
  - 操作页和局部进度 UI 能实时更新

## 10. API 交互与 Contract 接入文件清单

### 10.1 `packages/contracts/src/index.ts`

- 动作：`更新`
- 对应 Story：`S6-2`, `S6-3`, `S6-4`, `S6-5`
- 负责人泳道：`FE`
- 目的：
  - 确保前端可直接导入最新 DTO/types
- 验收：
  - Sprint 6 所需 contracts 均可被前端稳定引用

### 10.2 `apps/web/src/server/clients/contracts.ts`

- 动作：`新建`
- 对应 Story：`S6-2`
- 负责人泳道：`FE`
- 目的：
  - 对生成的合同做本地别名和二次导出
- 验收：
  - 页面和 DAL 不需要直接依赖生成产物路径细节

## 11. 测试文件清单

### 11.1 `apps/web/src/server/dal/events/get-event-dashboard.test.ts`

- 动作：`新建`
- 对应 Story：`S6-2`, `S6-3`
- 负责人泳道：`QA`, `FE`
- 最少场景：
  - 正常返回安全 DTO
  - 非法响应被正确转换
- 验收：
  - DAL 不是薄薄一层无测试包装

### 11.2 `apps/web/src/server/dal/events/get-event-workbench.test.ts`

- 动作：`新建`
- 对应 Story：`S6-2`, `S6-4`
- 负责人泳道：`QA`, `FE`
- 最少场景：
  - 正常返回 workbench DTO
  - branchId/versionId/horizon 透传正确
- 验收：
  - workbench 数据入口可回归

### 11.3 `apps/web/src/hooks/use-event-stream.test.ts`

- 动作：`新建`
- 对应 Story：`S6-6`
- 负责人泳道：`QA`, `FE`
- 最少场景：
  - 收到 `event.version.created` 时失效 dashboard/workbench query
  - 收到 `branch.updated` 时只失效 workbench
- 验收：
  - SSE 精确失效规则受测试保护

### 11.4 `apps/web/src/hooks/use-operation-stream.test.ts`

- 动作：`新建`
- 对应 Story：`S6-6`
- 负责人泳道：`QA`, `FE`
- 最少场景：
  - 收到 `operation.progress` 更新 store
  - 收到 `operation.completed` 后刷新相关 query
- 验收：
  - 操作进度流不会回退成手工刷新

### 11.5 `apps/web/src/components/group/GroupReactionMatrixClient.test.tsx`

- 动作：`新建`
- 对应 Story：`S6-4`
- 负责人泳道：`QA`, `FE`
- 最少场景：
  - 正确渲染矩阵字段
  - 筛选状态生效
- 验收：
  - workbench 核心组件有最小可回归测试

### 11.6 `apps/web/src/components/market/PricingStateCardClient.test.tsx`

- 动作：`新建`
- 对应 Story：`S6-4`
- 负责人泳道：`QA`, `FE`
- 最少场景：
  - 不同 pricing state 渲染正确
- 验收：
  - 定价状态展示不回退

### 11.7 `apps/web/e2e/events-workbench.spec.ts`

- 动作：`新建`
- 对应 Story：`S6-3`, `S6-4`, `S6-5`, `S6-6`
- 负责人泳道：`QA`
- 最少场景：
  - 打开事件列表
  - 进入事件首页
  - 进入 workbench
  - 打开操作页
  - 看到审计页
- 当前阶段：
  - 可使用受控测试数据
- 验收：
  - Sprint 6 MVP 关键页面可端到端走通

## 12. 样式与共享 UI 文件清单

### 12.1 `apps/web/src/styles/globals.css`

- 动作：`更新`
- 对应 Story：`S6-1`
- 负责人泳道：`FE`
- 目的：
  - 提供基础布局、间距、数据卡片、表格和面板样式
- 当前阶段：
  - 以结构清晰、密度适中为优先
- 验收：
  - 页面不是纯裸骨架

### 12.2 `apps/web/src/components/shared/PageShell.tsx`

- 动作：`新建`
- 对应 Story：`S6-1`, `S6-3`, `S6-4`, `S6-5`
- 负责人泳道：`FE`
- 目的：
  - 统一页面外层布局
- 验收：
  - 各页结构一致，不重复写壳层布局

### 12.3 `apps/web/src/components/shared/DataState.tsx`

- 动作：`新建`
- 对应 Story：`S6-3`, `S6-4`, `S6-5`
- 负责人泳道：`FE`
- 目的：
  - 统一 loading、empty、error 展示
- 验收：
  - 页面状态展示风格统一

## 13. 文档与说明文件

### 13.1 `apps/web/README.md`

- 动作：`更新`
- 对应 Story：`S6-1` 到 `S6-6`
- 负责人泳道：`FE`
- 目的：
  - 说明页面结构、DAL 规则、SSE 接入方式
- 验收：
  - 新成员可快速理解前端边界

### 13.2 `frontend-backend-technical-solution.md`

- 动作：`按需更新`
- 对应 Story：`S6-2`, `S6-4`, `S6-6`
- 负责人泳道：`FE`
- 目的：
  - 如实际前端目录或 DAL 边界和方案有必要调整，则同步文档
- 验收：
  - 方案文档与最终实现一致

## 14. Sprint 6 推荐实施顺序

建议按以下顺序执行：

1. 固定 `api-client`、DAL、DTO
2. 固定 `query-keys.ts`
3. 实现 `/events` 和 `/events/[eventId]`
4. 实现 workbench 页面壳和 `ui-workbench-store`
5. 实现分支树、群体矩阵、定价状态、热力图、建议组件
6. 实现审计页和操作页
7. 接入 SSE hooks 和 operation store
8. 补 DAL、hooks、组件和 e2e 测试

原因：

- 先固定数据获取边界，再做页面，能避免页面里直接写 fetch
- 先固定 query key，再接 SSE，能避免后面全量重命名
- 审计页和操作页可晚于 dashboard/workbench，因为依赖较少

## 15. Sprint 6 合并门槛

Sprint 6 只有在以下条件全部满足时才能视为完成：

1. 事件列表页可用
2. 事件首页可用
3. workbench MVP 可用
4. 审计页和操作页可用
5. 所有页面通过 DAL 获取数据
6. SSE 已接入并能精确失效 query
7. 关键前端测试已通过

## 16. Sprint 6 输出给 Sprint 7 的交接物

Sprint 6 结束时，必须明确交付给 Sprint 7：

- 稳定的页面路由结构
- 稳定的 DAL 入口
- 稳定的 query key 定义
- 稳定的 SSE hook 和 store 结构
- 可演示的 dashboard/workbench/audit/operation 页面

若以上交接物不完整：

- Sprint 7 接权限与审批时会反复重改页面和数据流
- OIDC、RBAC、审计 UI 会缺少稳定落点
