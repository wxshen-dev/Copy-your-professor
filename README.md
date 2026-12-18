# CourseLens

**AI Study Assistant · 从每周阅读到期末复习**

CourseLens 是一款在本机运行的 AI 学习助手。它把分散在 Canvas 模块、公告和作业里的资料与本地文件放在同一门课下，减少反复下载、整理和向 AI 重新介绍课程背景的工作。

- **这周要做什么？** 按周查看阅读、讨论、作业和考试，分清哪些要在 Canvas 发帖，哪些已经提交。
- **资料在哪里？** 从每周阅读清单直接打开本地附件，也可以按用途、模块或文件格式查找。经你授权，AI 可以根据课程内容提出分类建议，由你决定是否采用。
- **复习该抓哪些重点？** 结合大纲、课堂材料和评分标准，梳理教授重视的概念、推理方式和作答要求。通过来源定位核对原文，再用练习检验理解。

CourseLens 区分课程原文、可核实的教授陈述、AI 推断和学生作品。Canvas 只读，云端推理默认关闭。

> Phase 0–3 已完成各自的阶段验收。真实 Canvas 已验证课程预览和单课部分同步，详见 [Canvas 验证记录](qa/phase-2.md)。Phase 4–8 已有可运行的独立功能，真实课堂、多说话人准确度、模型评分等门槛尚未完成。参见 [各阶段验收记录](qa/)。

## 当前可用功能

| 模块 | 当前范围 |
| --- | --- |
| 课程与资料 | 只读同步 Canvas，导入本地文件，按周、用途和模块浏览资料，在原文处打开附件或查看访问限制。 |
| 学习与知识 | 来源关联的知识点、概念关系、推理路线、基础阅读与回忆记录；课程知识图和 Professor Lens 支持证据查看及逐条候选审核。 |
| 考核与练习 | Exam Prep 记录考核范围、重要性与时间预算；Today 展示计划。Study/Practice 支持有来源的手工题、路线题、答后 rubric 和自查。模拟考试仅用明确纳入范围的有来源题目，保存答案并在提交后显示自查标准；未做模型评分或掌握度升级。 |
| 作业资料 | 在 Materials 查看作业说明、提交记录和截止时间，查找相关阅读、课件与公告，下载包含作业要求、可用评分标准和本地原件的 ZIP。写作与提交使用外部工具。 |
| Live Classroom | 获准后由浏览器麦克风发送音频到本机 FastAPI；本地 ASR 生成字幕。可暂停、恢复、结束并保存最终转写；匿名 Speaker 编号是自动估计，不判断教授或学生身份。课后可将转写片段排入待审核证据。 |
| 文字推理 | 支持官方 Codex 和 Claude CLI，启用后可能使用账号的云端额度。已用 Codex CLI 验证真实课程分类。其他模型任务的验证情况见各阶段记录。 |

在 Settings 中测试连接并预览课程。添加到本机后，选择 Sync sources 才会导入资料。资料页显示上次同步日期。部分课程未开放完整目录，系统仍会读取模块及正文中直接链接的可访问页面、讨论主题说明和附件。页头只显示资料数量和上次同步日期。失效链接和不可用的嵌图只在原文标注。目录权限受限不触发重试提醒，连接、授权或服务故障导致同步未完成时才提示。嵌图在本地原文中显示，讨论回复和测验题目不导入。提交检查时间只在 Submissions 显示。文件列表不可用时，能否保存某个内嵌附件仍取决于这个链接的实际权限。详见 [资料库验证记录](qa/materials-library.md)。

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

如果本机 8000 已占用，可在 `frontend/.env.development.local` 设置 `CYP_DEV_API_PORT=8001`，同时把启动命令和健康检查的端口改为 8001。修改后重启 Vite，HTTP 和 WebSocket 共用这个端口。

在 Materials 点 **Sync Canvas** 会检查可访问的课程文件、模块页面、正文链接及公告附件。支持 PDF、纯文本、Word、PowerPoint、Excel、CSV/TSV、OpenDocument 和常见图片，单件上限 20 MB。PDF 可本地打开，Office 等原件可从本机下载，不生成虚构的正文或页码。

### 按课程整理 Materials

- **This week** 显示本周的课程安排和同模块资料。用左右箭头切换周次，点 **Today** 回到本周。行动提示与个人提交状态分别显示。

- 所有资料都有一级用途。每组至少有两个匹配的已保存二级分类时才展开。展开后，只有一级用途的资料按实际活动或来源分列，例如讨论、通知、课程文件和笔记。所有子项计数之和等于一级总数。只有一个细分类时，直接浏览整组，也可以搜索已保存的分类名称。待审建议在确认前不会改变归属。
- 点击侧栏 **Courses** 选择或新建课程后直接进入 **Materials**。课程标识显示在页面标题上方。旧 Overview 和 Assignments 书签也会打开资料页。
- **Settings** 用于连接 Canvas、导入课程、同步资料和检查本机 AI 工具。检查只确认可执行文件是否可用，不调用模型。
- **Knowledge → Generate map** 选择本课可分享的资料。长文会抽样，预览会列出覆盖缺口。确认后合并概念、关系和推理路线，保留已有笔记。每次最多选择 150 份资料，合并后的整图上限为 250 个概念。
- **Live Classroom** 只列出当前课程的课堂。选中一节课即可载入对应资料。已同步的课表、课程安排及能明确识别的调整公告会在打开时生效。时间按设备所在时区显示。课表将教学周放在日期前，保留原编号。点击 **Open Canvas** 打开对应的课程主页，再从课程内进入会议。
- **Build schedule with AI** 可选本课讲义、日程和公告，不要求有大纲。确认后通过 Codex CLI 或 Claude Code 发送所选节选，可能消耗云端账号额度。核对日期和引文后点击 **Use this schedule** 才会替换这门课的本地课表。**Use synced times** 可恢复同步资料推算的时间。
- **Live Classroom → Discussion support** 可在课前选择资料或导入 PDF、PPTX、DOCX 和 TXT，生成本课背景。点击 Start session 后随课堂保存。可使用 No microphone，只粘贴文字或 PNG、JPEG 截图提问。右侧可选择附带课堂背景和此前最多六段转写。左侧 Translate 使用浏览器本地语言包。
- **End class → Summarize** 经授权后，根据最终转写生成一至三星复习重点。长课会节选，星级仅代表复习优先级。核对原句和时间后勾选重点，点击 Save as map source，再从 Knowledge 生成预览。
- **本机 CLI** 在本机忽略的 `.env` 配置 `STUDY_CLI_ENABLED=true` 后重启后端，仅开放上述按次确认的请求。未设置时沿用 `CLOUD_LLM_ENABLED`。Codex CLI 和 Claude Code 可能向云端发送已确认的内容并消耗账号额度。请仅分享获准的资料。
- **By module** 保留 Canvas 的教学顺序，**All materials** 统一列出资料。**Filters** 按课程提供 Canvas 类型、文件格式、提交状态和截止日期。找讲义可选 **File format → PDF**，查看七天内截止且显示未提交的活动可选 **Unsubmitted + Next 7 days**。Canvas 标为 **Missing** 的活动需单独查看。
- **By purpose** 将大纲置顶，其余六组按本课内容显示，包括作业、考试与测验、阅读与资源、课堂与讨论、通知、课程信息。点击带箭头的一级分类，在该行下方选择本课的二级分类。再点一级可收起。窄屏下点组内的 **All** 查看整组，用 **Purposes** 返回。没有保存分类时按来源和活动展示。有待审建议时，使用 页头的 **Review suggestions**。用途分组的数量不能用来判断要提交多少份作业。
- 点预览里的分类标签，只改当前资料。可选一级或本课的二级分类，默认锁定。同步不会改写已保存的选择。批量管理在 **By purpose → Manage**。用 **Edit subcategories** 编辑名称、说明和所属组，选 **Keep each item in its own group** 可以让同一二级分类保留资料各自的一级组。
- **Materials → Find references** 优先显示已有清单。若课程允许，使用 ChatGPT 登录本机 Codex CLI，可在根目录 `.env` 中单独设置 `CODEX_REFERENCES_ENABLED=true` 并重启后端。此项未设置时沿用 `CLOUD_LLM_ENABLED`。只有确认 **Find with Codex** 才向 OpenAI 发送一次作业要求、同课 Canvas 标题及短摘录，可能消耗账号额度。Refresh 也需要再次确认。仅打开或下载已保存清单无需调用模型。
- **Manage → Get AI suggestions** 默认关闭。若课程允许，用户可自行配置 `CLOUD_LLM_ENABLED=true`，重启后端并使用已登录的官方 Codex 或 Claude CLI。每轮需要明确授权，可能消耗账号额度。发送内容包括课程和模块名称、分类定义、范例标题、待处理资料标题与短摘录，首次还会附上有界的课程目录。课堂转写和手动锁定的资料排除在外。
- 默认只为新资料和标题或正文有变化的资料生成建议。重新审查全部可选资料需主动选择，现有待审建议保留。**Review suggestions** 可比较、接受或拒绝建议，**Manage → History & undo** 可撤销仍为最新记录的归类。撤销保留已创建的分类名称。模型不可用时仍能手工整理。

进入 **Submissions**，在 **Filters** 按截止日期和提交方式筛选，状态直接从目录选择。进出 **Submissions** 保留搜索词和截止日期，清除不适用的条件。**Unsubmitted** 表示 Canvas 显示未提交，**Missing** 表示 Canvas 明确标记缺交，**Grade recorded** 表示有评分记录但缺少提交凭据。**All online work** 是跨状态汇总。零分作业也可能必交，特殊要求可用信息按钮核对原文。**Check submissions** 只更新当前课程的作业元数据和个人提交状态。其他资料视图的 **Sync Canvas** 还会刷新课程资料。可用 **Upload files** 导入本地文件，包括纯文本文件。两者由用户发起，不在后台轮询。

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

[AGENTS.md](AGENTS.md) 定义开发规范，[架构说明](ARCHITECTURE.md) 标明代码归属与依赖方向。设计提示词、设计文档、实施计划、前端验收清单、原型和课程资料只保留在本机，由 `.gitignore` 排除。新克隆的仓库可以开发通用课程流程。复现原型视觉对比或本机课程参考视图时，需要另行提供相应的本地文件。

本项目目前是开发中的本机原型；请以各阶段 `qa/phase-*.md` 的实际测试结果和未验证项为准。
