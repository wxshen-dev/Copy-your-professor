# 架构重构记录（2026-12-12）

## 改动

- 将 FastAPI 路由集中到 `backend/app/api/`，业务和事务放入 `services/`，请求类型放入 `contracts/`，ORM、会话与知识图批量读取放入 `persistence/`，提供方适配放入 `integrations/`，配置和业务错误放入 `core/`。
- 消除 Graph、Lens、Candidates、Live、Canvas 从其他路由文件导入业务函数的依赖；服务错误由 API 统一翻译为原有 HTTP 格式。保留 API 路径与数据库模式。
- 前端拆出 `app/`、按工作流组织的 `features/`、`shared/api/` 与 `shared/ui/`；Materials、Knowledge、Study 各自有页面文件。Materials 页面的粘贴表单、统计、来源列表、详情、Canvas 模块面板已按职责分成组件。四个搬迁的 CSS 文件与重构前逐字节相同。
- 学习服务按资料、知识点、练习拆分；Canvas 服务按连接、导入同步、目录读取拆分。对应 API 入口保持原路径和请求响应格式。
- 新增 `backend/tests/test_architecture.py`，阻止服务层反向依赖 API/FastAPI，以及 API 直接执行 SQL 或提交事务。

## 实际验证

- 重构前：PostgreSQL 集成测试 30/30 通过；前端 `npm run build` 通过。
- 重构后：PostgreSQL 集成测试 31/31 通过，其中既有 10/100 行查询数回归测试；前端 `npm run build` 通过。
- `alembic current` 显示 `0016_lecture_speaker_profiles (head)`；`alembic check` 报告无新升级操作。
- 先在既有 Canvas fixture 服务上检查新前端的 Today → Courses、打开/取消新增课程对话框、Settings、Knowledge、Live Classroom、Materials、Study，并观察 Today、Study 截图及无课程空状态。随后在独立端口启动**重构后的** FastAPI 与 Vite，用现有本机测试课程实际浏览 Today、Materials、Knowledge、Professor Lens、Live Classroom；相关 API 请求均返回 200，观察了 Classroom 截图。临时服务已关闭。未在本次重构中做全页原型视觉差异验收，也未测试真实 Canvas/文字模型/私人课堂录音。
- 知识图读取移到 `persistence/graph_queries.py` 后，10/100 节点的完整 API 请求均为 **5 条 SQL**。重新运行 `qa/phase3_query_plan.py` 的 100 行事务回滚 fixture：图节点读取执行 0.056 ms，定向关系读取执行 0.049 ms；小表顺序扫描与内存排序符合该数据量。原始本机输出在被 Git 忽略的 `data/qa/phase3-plan-refactor.txt`。这些数字只代表该测试数据与本机环境。

## 本轮继续拆分后的验证

- PostgreSQL 集成测试 **31/31** 通过；前端 `npm run build` 通过。API 路径、数据库表与查询逻辑未改。
- 在单独启动的 Vite 端口，通过本机 `cyp_test` 和明确标记的 Canvas fixture 实际浏览 Materials：确认空状态、打开/取消粘贴表单、保存文字资料后出现 2 个带段落定位的 passage、选中第二段建立知识点、搜索无结果状态。查看页面截图并与 `ui-reference/04_materials.png` 对照：主要布局、栏位、字体与色彩结构保留；测试数据与原型示例内容不同，未把此检查记为完整逐状态视觉验收。旧 Vite 进程在浏览器中白屏，重启后 `http://127.0.0.1:5173/` 正常渲染。
- 浏览器产生的 QA 课程和资料只写入隔离的 `cyp_test`，最终测试后清理；未连接真实 Canvas。
- `contracts/schemas.py` 尚集中多个 API 契约，后续修改相关契约时可按用途迁移。Phase 4 的真实课堂与外部提供方验收状态不因结构重构而改变。
