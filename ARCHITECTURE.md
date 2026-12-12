# 项目架构与代码归属

本文件记录已经落地的目录结构与依赖方向。产品原则和阶段验收分别以 `AGENTS.md`、`IMPLEMENTATION_PLAN.md`、`FRONTEND_ACCEPTANCE.md` 为准。此次重构没有改变 API 路径、数据库表、Alembic 修订或页面设计。

## 后端目录

| 目录 | 职责 | 例子 |
| --- | --- | --- |
| `backend/app/main.py` | 组装应用、注册路由、健康检查 | 不承载课程业务 |
| `backend/app/api/` | HTTP/WebSocket 路径、输入输出、依赖注入、协议错误翻译 | `courses.py`、`learning.py`、`live_audio.py` |
| `backend/app/services/` | 用例、课程规则、状态变更、事务、查询 | `materials.py`、`candidates.py`、`canvas_sync.py` |
| `backend/app/contracts/` | Pydantic 请求/响应模型和跨模块类型 | `graph.py`、`lens.py`、`schemas.py` |
| `backend/app/persistence/` | SQLAlchemy ORM 映射、会话和复杂批量查询 | `models.py`、`database.py`、`graph_queries.py` |
| `backend/app/integrations/` | 外部或本机提供方适配 | Canvas 客户端、官方 CLI 文字模型、本机说话人特征 |
| `backend/app/core/` | 配置与通用业务错误 | `config.py`、`errors.py` |

依赖方向是 `api -> services -> persistence/integrations`。API 只处理协议和调用；服务不能导入 API，也不依赖 FastAPI。服务抛出 `UseCaseError`，API 统一映射成原有 HTTP 错误格式。WebSocket API 负责音频帧和事件协议；转写、匿名说话人估计、最终片段持久化在服务层。

ORM 模型就是持久化实体，不再复制一套一一对应的“实体层”。当前没有独立的记忆产品能力，因此不建空的 `memory/`。课程知识与来源证据保存在 PostgreSQL 中。

## 前端目录

| 目录 | 职责 |
| --- | --- |
| `frontend/src/entry.tsx`、`app/App.tsx` | 启动、导航、课程选择与路由 |
| `frontend/src/features/` | Today、Courses、Overview、Settings、Learning、Knowledge、Lens、Candidates、Live 的页面和交互组件 |
| `frontend/src/shared/api/` | 单一 HTTP 客户端、按工作流拆分的端点及 `types/` 类型文件 |
| `frontend/src/shared/ui/` | 复用的视觉组件；持续按原型和截图完善设计系统 |

界面仍以 `DESIGN` 文档和本机 `ui-reference/` 为基准。此次仅搬迁组件和 API 调用，没有改 CSS 或删掉页面交互。`shared/api/index.ts` 提供聚合入口，便于页面使用；实际端点分别由 7 个工作流模块维护。

## 已消除的耦合

- `main.py` 不再承载课程与设置路由。
- Graph、Lens、Candidates、Live 和 Canvas 不再从其他路由模块导入业务函数或请求类型。
- 资料解析和落盘在 `services/materials.py`；课堂最终转写在 `services/live_audio.py`。
- 前端原 `main.tsx` 的四个页面和应用壳分开；Learning 的 Materials、Knowledge、Study 页面分开；Materials 的来源列表、详情、粘贴表单、统计和 Canvas 模块面板各自有组件；原 `api.ts` 的类型、请求客户端、端点按工作流分开。
- `backend/tests/test_architecture.py` 检查服务层不得导入 FastAPI/API，API 不得直接执行 SQL 或提交事务。

## 后续维护重点

学习用例已拆成 `learning_materials.py`、`learning_concepts.py`、`learning_practice.py`；Canvas 用例已拆成 `canvas_access.py`、`canvas_import.py`、`canvas_catalog.py`。`api/learning.py` 和 `api/canvas.py` 只做请求协议与调用，未增加纯转发服务层。`contracts/schemas.py` 仍集中课程与学习的 API 模型，可在后续实际修改这些契约时按用途迁移；不要为了目录对称建立空层。

每个多文件功能或 Phase 完成前，按 `AGENTS.md` 进行架构审查。数据库读取变更继续做 PostgreSQL 查询数与执行计划检查；页面变更继续做浏览器操作、截图与原型对比。本次结构调整没有更改 SQL 查询形状或页面样式；已有回归测试保留。
