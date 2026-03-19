# 面向金融政策与地缘冲突的事件驱动型多群体行为预测引擎

> Sprint 7 逐文件实现清单  
> 版本：v1.0  
> 日期：2026-03-18

## 1. 文档目的

把 [sprint-backlog.md](/home/zo0043/github/zeroFish/sprint-backlog.md) 中 `Sprint 7` 的 Story 下钻到文件级，实现“认证、授权、审批、审计、可观测性可以直接按文件开工”。

本清单只覆盖：

- `S7-1` OIDC 集成
- `S7-2` RBAC 与属性约束
- `S7-3` Advice 审批流
- `S7-4` 审计与可观测性

## 2. Sprint 7 目标

Sprint 7 结束时，仓库必须满足：

1. API 不再使用 stub principal
2. 前后端都能基于真实会话识别用户和 workspace
3. `RBAC + workspace` 边界在 API 层生效
4. Advice 审批与拒绝已可用
5. 关键命令都有审计留痕
6. API、workflow、consumer、前端具备基础 trace
7. Sprint 8 可以在此基础上做正式测试和 staging 验收

Sprint 7 不做：

- 复杂组织架构同步
- 多 IdP 兼容层
- 细粒度 ABAC 引擎
- 合规模板中心
- 完整 SIEM 对接

## 3. 当前基线约束

Sprint 7 默认建立在 Sprint 6 已完成的前提上：

- 前端已有 dashboard/workbench/audit/operation 页面
- API 已有 command/query/projection/workflow 基础闭环
- Advice card 已能生成但审批流尚未真正落地
- `services/api/app/api/dependencies.py` 当前仍是 stub principal 方案

Sprint 7 必须遵守：

1. 权限控制最终必须在 API 侧强制，不依赖前端页面隐藏。
2. 所有审批与状态变更都必须写审计。
3. 审计必须能回答“谁在什么时候对什么做了什么”。
4. 可观测性先保证 trace 主链路贯通，不追求指标和日志体系一次性做满。

## 4. 认证与授权边界

Sprint 7 需要正式落地以下边界：

- 身份识别：
  - `user_id`
  - `workspace_id`
  - `roles`
  - 可选属性，如 `desk`、`coverage`
- API 授权：
  - 事件查看
  - 事件修改
  - 分支修改
  - Advice 审批
  - 审计查看
- 前端会话：
  - 服务端读取会话
  - 页面级粗粒度拦截
  - 组件级展示控制

## 5. API 认证文件清单

### 5.1 `services/api/app/core/config.py`

- 动作：`更新`
- 对应 Story：`S7-1`
- 负责人泳道：`Platform`, `BE-API`
- 目的：
  - 增加 OIDC 相关配置
- 最少配置：
  - `OIDC_ISSUER_URL`
  - `OIDC_AUDIENCE`
  - `OIDC_CLIENT_ID`
  - `OIDC_JWKS_URL`
  - `OIDC_REQUIRED`
- 验收：
  - API 能在不同环境读取统一的认证配置

### 5.2 `services/api/app/infrastructure/auth/__init__.py`

- 动作：`新建`
- 对应 Story：`S7-1`, `S7-2`
- 负责人泳道：`BE-API`
- 目的：
  - 形成认证授权基础包入口

### 5.3 `services/api/app/infrastructure/auth/principal.py`

- 动作：`新建`
- 对应 Story：`S7-1`
- 负责人泳道：`BE-API`
- 目的：
  - 定义运行期 principal 模型
- 至少字段：
  - `user_id`
  - `workspace_id`
  - `roles`
  - `attributes`
- 验收：
  - API、应用层、审计层使用统一 principal 对象

### 5.4 `services/api/app/infrastructure/auth/oidc.py`

- 动作：`新建`
- 对应 Story：`S7-1`
- 负责人泳道：`BE-API`
- 目的：
  - 处理 OIDC token 或 session 的解析与校验
- 至少能力：
  - 解析 bearer token 或服务端 session
  - 校验 issuer、audience、签名
  - 提取 claims
- 当前阶段：
  - 先以单一 IdP 为目标
- 验收：
  - API 不再依赖假 principal

### 5.5 `services/api/app/infrastructure/auth/rbac.py`

- 动作：`新建`
- 对应 Story：`S7-2`
- 负责人泳道：`BE-API`
- 目的：
  - 固定角色与权限映射
- 首批角色：
  - `researcher`
  - `portfolio_manager`
  - `risk_manager`
  - `admin`
  - `auditor`
- 至少能力：
  - `can_view_event`
  - `can_modify_event`
  - `can_modify_branch`
  - `can_review_advice`
  - `can_view_audit`
- 验收：
  - 角色权限有单一判断入口

### 5.6 `services/api/app/infrastructure/auth/workspace_guard.py`

- 动作：`新建`
- 对应 Story：`S7-2`
- 负责人泳道：`BE-API`
- 目的：
  - 强制 `workspace_id` 边界
- 至少能力：
  - 校验查询结果属于当前 workspace
  - 校验命令目标属于当前 workspace
- 验收：
  - 跨 workspace 访问会被拒绝

### 5.7 `services/api/app/api/dependencies.py`

- 动作：`更新`
- 对应 Story：`S7-1`, `S7-2`
- 负责人泳道：`BE-API`
- 目的：
  - 用真实 principal 解析替换当前 stub
- 必须调整：
  - 移除或废弃 `get_current_principal` 中的硬编码用户
  - 引入 OIDC/session principal 解析
  - 增加按角色校验的依赖工具
- 验收：
  - 所有路由都基于真实 principal 工作

## 6. API 授权与审批文件清单

### 6.1 `services/api/app/application/advice/__init__.py`

- 动作：`新建或完善`
- 对应 Story：`S7-3`
- 负责人泳道：`BE-API`
- 目的：
  - 形成建议域应用层入口

### 6.2 `services/api/app/application/advice/commands.py`

- 动作：`新建或完善`
- 对应 Story：`S7-3`
- 负责人泳道：`BE-API`
- 目的：
  - 承载 Advice 审批与拒绝逻辑
- 至少实现：
  - `approve_advice_command`
  - `reject_advice_command`
- 必须处理：
  - 角色校验
  - 当前 review status 校验
  - 审批人记录
  - 审计写入
  - outbox 写入
- 验收：
  - Advice 审批不再是空路由

### 6.3 `services/api/app/application/advice/queries.py`

- 动作：`新建`
- 对应 Story：`S7-3`
- 负责人泳道：`BE-API`
- 目的：
  - 读取单条建议卡和建议列表
- 至少实现：
  - `get_advice_query`
  - `list_advice_query`
- 验收：
  - 审批前后建议状态可被稳定查询

### 6.4 `services/api/app/api/routes/advice.py`

- 动作：`更新`
- 对应 Story：`S7-3`
- 负责人泳道：`BE-API`
- 目的：
  - 实现审批与拒绝接口
- 必须调整：
  - 去掉 `not_implemented`
  - 接入 advice commands
  - 强制角色权限校验
- 验收：
  - `/api/v1/advice/{id}/approve` 和 `/reject` 已真实可用

### 6.5 `services/api/app/api/routes/events.py`

- 动作：`更新`
- 对应 Story：`S7-2`, `S7-4`
- 负责人泳道：`BE-API`
- 目的：
  - 在事件相关命令和审计读取上接权限控制
- 必须检查：
  - `create_event`
  - `attach_evidence`
  - `freeze_event`
  - `resume_event`
  - `get_event_audit`
- 验收：
  - 事件敏感操作不再默认所有用户都能做

### 6.6 `services/api/app/api/routes/branches.py`

- 动作：`更新`
- 对应 Story：`S7-2`
- 负责人泳道：`BE-API`
- 目的：
  - 对分支修改加角色校验
- 验收：
  - 非授权角色无法创建或修改分支

### 6.7 `services/api/app/api/routes/operations.py`

- 动作：`更新`
- 对应 Story：`S7-2`
- 负责人泳道：`BE-API`
- 目的：
  - 对 operation 查询做 workspace 边界限制
- 验收：
  - 不可跨 workspace 查看 operation

## 7. 审计文件清单

### 7.1 `services/api/app/infrastructure/db/repositories/audit.py`

- 动作：`更新`
- 对应 Story：`S7-3`, `S7-4`
- 负责人泳道：`BE-API`
- 目的：
  - 补齐结构化审计写入接口
- 至少实现：
  - `append_audit_log`
  - `append_audit_logs`
  - `list_audit_logs_for_event`
  - `list_audit_logs_for_target`
- 审计字段至少包含：
  - `actor_id`
  - `actor_roles`
  - `action`
  - `target_type`
  - `target_id`
  - `workspace_id`
  - `reason`
  - `before_snapshot`
  - `after_snapshot`
- 验收：
  - 审计记录可支撑“谁改了什么”

### 7.2 `services/api/app/application/audit/queries.py`

- 动作：`更新`
- 对应 Story：`S7-4`
- 负责人泳道：`BE-API`
- 目的：
  - 增加审计读取的角色校验
- 验收：
  - 非审计权限用户不可随意查看审计记录

### 7.3 `services/api/app/infrastructure/db/outbox_contracts.py`

- 动作：`更新`
- 对应 Story：`S7-3`, `S7-4`
- 负责人泳道：`BE-API`
- 目的：
  - 补 Advice 审批和关键审计相关事件 payload
- 至少补齐：
  - `advice.review.changed`
  - `event.audit.logged` 或等效内部事件
- 验收：
  - 审批动作可驱动前端和下游刷新

## 8. 前端认证与权限文件清单

### 8.1 `apps/web/src/server/auth/__init__.ts`

- 动作：`新建`
- 对应 Story：`S7-1`
- 负责人泳道：`FE`, `Platform`
- 目的：
  - 形成前端服务端认证包入口

### 8.2 `apps/web/src/server/auth/session.ts`

- 动作：`新建`
- 对应 Story：`S7-1`
- 负责人泳道：`FE`, `Platform`
- 目的：
  - 在服务端解析当前会话
- 至少输出：
  - `userId`
  - `workspaceId`
  - `roles`
  - `attributes`
- 验收：
  - Server Component 和 DAL 可统一拿到会话

### 8.3 `apps/web/src/server/auth/permissions.ts`

- 动作：`新建`
- 对应 Story：`S7-2`
- 负责人泳道：`FE`
- 目的：
  - 页面级和组件级粗粒度权限判断
- 至少实现：
  - `canViewAudit`
  - `canReviewAdvice`
  - `canModifyBranch`
- 验收：
  - 前端可基于会话做合理展示控制

### 8.4 `apps/web/src/middleware.ts`

- 动作：`新建或更新`
- 对应 Story：`S7-1`
- 负责人泳道：`FE`, `Platform`
- 目的：
  - 对需要认证的页面做粗粒度拦截
- 当前阶段：
  - 可先限制 `/events`、`/audit` 相关路由
- 验收：
  - 未登录访问受保护页面会被拦截或跳转

### 8.5 `apps/web/src/app/unauthorized.tsx`

- 动作：`更新`
- 对应 Story：`S7-2`
- 负责人泳道：`FE`
- 目的：
  - 提供明确的未授权反馈页
- 验收：
  - 越权时有稳定兜底页

### 8.6 `apps/web/src/components/shared/PermissionGate.tsx`

- 动作：`新建`
- 对应 Story：`S7-2`
- 负责人泳道：`FE`
- 目的：
  - 对组件级功能做显示控制
- 当前阶段适用：
  - 审计页入口
  - 建议审批按钮
  - 分支编辑入口
- 验收：
  - 权限受限功能不会直接展示给无权用户

### 8.7 `apps/web/src/components/risk/AdviceApprovalPanelClient.tsx`

- 动作：`新建`
- 对应 Story：`S7-3`
- 负责人泳道：`FE`
- 目的：
  - 在前端提供审批/拒绝操作入口
- 最少包含：
  - approve action
  - reject action
  - reason 输入
  - 当前审批状态展示
- 验收：
  - Advice 审批从界面上可执行

## 9. 可观测性文件清单

### 9.1 `services/api/app/infrastructure/observability/__init__.py`

- 动作：`新建`
- 对应 Story：`S7-4`
- 负责人泳道：`Platform`
- 目的：
  - 形成 API 可观测性包入口

### 9.2 `services/api/app/infrastructure/observability/tracing.py`

- 动作：`新建`
- 对应 Story：`S7-4`
- 负责人泳道：`Platform`
- 目的：
  - 初始化 API 侧 tracing
- 至少覆盖：
  - FastAPI 请求
  - DB 调用
  - Temporal 调度
  - outbox 消费入口
- 验收：
  - API 关键路径 trace 可见

### 9.3 `services/workflow-worker/app/observability/__init__.py`

- 动作：`新建`
- 对应 Story：`S7-4`
- 负责人泳道：`Platform`
- 目的：
  - 形成 worker 可观测性包入口

### 9.4 `services/workflow-worker/app/observability/tracing.py`

- 动作：`新建`
- 对应 Story：`S7-4`
- 负责人泳道：`Platform`
- 目的：
  - 初始化 worker 侧 tracing
- 至少覆盖：
  - workflow 执行
  - activity 执行
  - projection 刷新
- 验收：
  - workflow 主链路 trace 可见

### 9.5 `apps/web/src/lib/telemetry/tracing.ts`

- 动作：`新建`
- 对应 Story：`S7-4`
- 负责人泳道：`FE`, `Platform`
- 目的：
  - 前端最小 tracing/埋点入口
- 当前阶段：
  - 只需覆盖页面导航和关键操作点击
- 验收：
  - 前端具备最小可观测性接入点

### 9.6 `infra/otel/README.md`

- 动作：`新建`
- 对应 Story：`S7-4`
- 负责人泳道：`Platform`
- 目的：
  - 说明本地和 staging 的 OTel 接入方式
- 验收：
  - 可观测性接入方式有文档说明

## 10. 测试文件清单

### 10.1 `services/api/tests/api/test_authentication.py`

- 动作：`新建`
- 对应 Story：`S7-1`
- 负责人泳道：`QA`
- 最少场景：
  - 无效 token 被拒绝
  - 有效 principal 可访问受保护资源
- 验收：
  - API 认证链路有自动化保障

### 10.2 `services/api/tests/api/test_rbac.py`

- 动作：`新建`
- 对应 Story：`S7-2`
- 负责人泳道：`QA`
- 最少场景：
  - researcher 可查看事件
  - 非授权角色不可审批 advice
  - 非授权角色不可查看审计
  - 跨 workspace 访问被拒绝
- 验收：
  - 核心权限矩阵具备自动化保护

### 10.3 `services/api/tests/api/test_advice_review.py`

- 动作：`新建`
- 对应 Story：`S7-3`
- 负责人泳道：`QA`
- 最少场景：
  - approve 成功
  - reject 成功
  - 非法 review status 跳转被拒绝
  - 审批后写审计和 outbox
- 验收：
  - Advice 审批闭环具备自动化保障

### 10.4 `services/api/tests/api/test_audit_permissions.py`

- 动作：`新建`
- 对应 Story：`S7-4`
- 负责人泳道：`QA`
- 最少场景：
  - 审计员可查看
  - 普通角色被限制
  - 事件创建、冻结、审批都有审计记录
- 验收：
  - 审计链路和访问边界都可回归

### 10.5 `services/api/tests/integration/test_tracing_smoke.py`

- 动作：`新建`
- 对应 Story：`S7-4`
- 负责人泳道：`QA`, `Platform`
- 最少场景：
  - API 请求链至少能初始化 trace
  - workflow 路径至少能初始化 trace
- 验收：
  - 可观测性接入不是空壳

### 10.6 `apps/web/e2e/advice-approval.spec.ts`

- 动作：`新建`
- 对应 Story：`S7-2`, `S7-3`
- 负责人泳道：`QA`, `FE`
- 最少场景：
  - 具备审批权限的用户看到审批入口
  - 无权限用户看不到审批入口
  - 审批后页面状态刷新
- 验收：
  - 前端权限展示和审批交互可回归

## 11. 文档与说明文件

### 11.1 `apps/web/README.md`

- 动作：`更新`
- 对应 Story：`S7-1`, `S7-2`, `S7-3`
- 负责人泳道：`FE`
- 目的：
  - 说明前端会话、权限门禁和审批组件边界
- 验收：
  - 前端权限与会话规则有文档说明

### 11.2 `services/api/README.md`

- 动作：`更新`
- 对应 Story：`S7-1` 到 `S7-4`
- 负责人泳道：`BE-API`
- 目的：
  - 说明 API 认证方式、权限规则、审计与 trace 接入
- 验收：
  - 后端治理边界可被快速理解

### 11.3 `lane-execution-checklist.md`

- 动作：`按需更新`
- 对应 Story：`S7-1` 到 `S7-4`
- 负责人泳道：`Platform`
- 目的：
  - 若实际 OIDC、RBAC、OTel 接入顺序有调整，则同步泳道清单
- 验收：
  - 执行清单与实际推进一致

## 12. Sprint 7 推荐实施顺序

建议按以下顺序执行：

1. 固定 API 侧 OIDC 配置和 principal 模型
2. 替换 `dependencies.py` 中的 stub principal
3. 落 RBAC 和 workspace guard
4. 实现 advice commands 和 advice routes
5. 补事件、分支、审计路由上的权限控制
6. 落前端 `session.ts`、`permissions.ts`、`middleware.ts`
7. 落审计与 outbox 扩展
8. 接 API、worker、前端 tracing
9. 补认证、RBAC、审批、审计、trace 测试

原因：

- 先替换 principal，后续权限、审批、审计都才能建立在真实身份上
- 先后端强制，再前端展示，避免前端先做了但后端仍无约束
- trace 放在后半段，避免前期频繁改初始化路径

## 13. Sprint 7 合并门槛

Sprint 7 只有在以下条件全部满足时才能视为完成：

1. API 已移除 stub principal
2. OIDC/session principal 解析已可用
3. RBAC 和 workspace 边界已生效
4. Advice 审批/拒绝已可用
5. 关键命令已写审计
6. API、worker、前端至少具备基础 tracing
7. 权限和审批相关测试已通过

## 14. Sprint 7 输出给 Sprint 8 的交接物

Sprint 7 结束时，必须明确交付给 Sprint 8：

- 稳定的 principal 模型
- 稳定的 RBAC 规则
- 稳定的 advice review 状态流转
- 稳定的审计记录结构
- 稳定的 tracing 初始化方式

若以上交接物不完整：

- Sprint 8 的权限测试会持续返工
- staging 验收无法真实模拟生产治理边界
