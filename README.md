# Copy Your Professor

面向单个学生、在本机运行的课程学习工作台。产品围绕三件事组织资料和练习：**了解教授重视什么、理解教授如何推理、按课程的考核要求作答**。它区分课程原始来源、可核实的教授陈述、AI 推断和学生作品，不把推断包装成教授原话或确定的考题。

> 开发状态：Phase 0–3 已完成各自的阶段验收；Phase 4（Live Classroom）已有可运行的本地转写与课后审核链路，但真实课堂、多说话人准确度和外部文字模型尚未完成验收。Phase 5–8 仍待开发。参见 [实施计划](IMPLEMENTATION_PLAN.md)与 [Phase 4 记录](qa/phase-4.md)。

## 当前可用功能

| 模块 | 当前范围 |
| --- | --- |
| 课程与资料 | 本地课程、设置、PDF/文本导入、可定位的来源段落；Canvas 只读连接、预览与同步流程已实现，真实学校账号未验证。 |
| 学习与知识 | 来源关联的知识点、概念关系、推理路线、基础阅读与回忆记录；课程知识图和 Professor Lens 支持证据查看及逐条候选审核。 |
| Live Classroom | 获准后由浏览器麦克风发送音频到本机 FastAPI；本地 ASR 生成字幕。可暂停、恢复、结束并保存最终转写；匿名 Speaker 编号是自动估计，不判断教授或学生身份。课后可将转写片段排入待审核证据。 |
| 文字推理 | 预留官方 Codex/Claude 非交互 CLI。默认关闭；启用后可能使用账号的云端额度。当前没有真实账号推理的验收结论。 |

完整的作业、考试规划与分级练习仍在后续阶段。界面中的未完成入口会明确显示状态，不代表已有可用功能。

## 技术结构

- 前端：React、TypeScript、Vite。
- 后端：FastAPI、SQLAlchemy 2、Alembic。
- 数据：本机 PostgreSQL 16；原始上传文件保存在本机 `data/`。
- 音频：本地 `faster-whisper` 转写与 [3D-Speaker](https://github.com/modelscope/3D-Speaker) 声音特征模型；不上传原始录音。课堂运行期间的临时声音特征保存在本机 PostgreSQL，结束课堂时清除，最终转写及匿名编号保留。

后端按 `api/`、`services/`、`contracts/`、`persistence/`、`integrations/`、`core/` 分层；前端按 `app/`、`features/`、`shared/api/`、`shared/ui/` 分工。数据库迁移位于 `backend/alembic/versions/`，`qa/` 保存阶段记录与非真实账号测试工具。文件归属与依赖方向见 [架构说明](ARCHITECTURE.md)。

## 本机启动（Windows PowerShell）

需要 Python 3.12、Node.js/npm 和 Docker。以下命令在项目根目录执行。

1. `Copy-Item .env.example .env`，编辑 `.env`：为 `CYP_DB_PASSWORD`、`DATABASE_URL` 和 `TEST_DATABASE_URL` 中的密码设置**同一个**本机密码。`.env` 已被 Git 忽略。
2. `docker compose up -d`
3. `py -3.12 -m venv .venv`
4. `.\.venv\Scripts\python.exe -m pip install -e ".\backend[test]"`
5. `Push-Location backend; ..\.venv\Scripts\python.exe -m alembic upgrade head; Pop-Location`
6. 在一个终端启动 API：`.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000`
7. 在另一个终端运行：`Push-Location frontend; npm ci; npm run dev -- --host 127.0.0.1`
8. 打开 `http://127.0.0.1:5173/`。API 健康检查是 `http://127.0.0.1:8000/health`。

### 本地课堂转写

基础安装不包含语音模型。要使用麦克风字幕和匿名说话人编号，再执行：

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".\backend[asr-feasibility]"
.\.venv\Scripts\python.exe qa\download_speaker_model.py
```

下载脚本从公开发布源获取模型并核对固定 SHA-256；模型保存在 Git 忽略的 `data/models/`。首次使用 Whisper 时还需要取得所选本地 ASR 模型。短句、噪声、多人同段说话可能导致 `Speaker uncertain` 或编号错误；编号只用于同一节课，不是身份识别。

课堂录音必须符合实际许可。Canvas token 只放在本机 `.env`；连接器只读取 Canvas。`CLOUD_LLM_ENABLED=false` 是默认值；开启文字模型前，请确认账号额度、隐私路径及课程 AI 使用规则。

## 测试

```powershell
.\.venv\Scripts\python.exe backend\scripts\init_test_db.py
Push-Location backend; ..\.venv\Scripts\python.exe -m pytest -q; Pop-Location
Push-Location frontend; npm run build; Pop-Location
```

测试会清理 `TEST_DATABASE_URL` 指向的数据库中的测试表。**不要将其指向应用数据库或保存了需保留课堂会话的数据库。** 不提供真实 Canvas、付费模型或私人录音时，相关外部集成仍为未验证；测试使用明确标记的 fixture。

## 设计与本机参考文件

[AGENTS.md](AGENTS.md) 定义长期开发规范；[架构说明](ARCHITECTURE.md) 标明代码归属与依赖方向；[设计文档](Copy_Your_Professor_DESIGN_v0.5.md)、[实施计划](IMPLEMENTATION_PLAN.md) 和 [前端验收标准](FRONTEND_ACCEPTANCE.md) 定义产品与界面要求。原型 HTML、课程知识图、课程 fixture、原型截图和设计压缩包只保留在本机，**不提交到 GitHub**。这些文件由 `.gitignore` 排除；已被 Git 跟踪的文件仍需单独从索引移除。因此新克隆的仓库可以开发通用课程流程，但若要复现原型视觉对比或本机课程参考视图，需要由文件持有人自行放回相应的本机路径。

本项目目前是开发中的本机原型；请以各阶段 `qa/phase-*.md` 的实际测试结果和未验证项为准。
