# CourseLens — 分阶段实施方案

### 持续验收补充

- 第一批清理后保留 10 个主页面。旧 Overview 和 Assignments 书签打开 Materials。去掉重复的顶栏、无效偏好、重复按钮和无内容的辅助面板。保留各学习入口，后续合并方案单独讨论。
- **Knowledge 后续方向，待单独设计。** AI 根据获准使用的同课资料组织成系统的学习地图，学生能查证来源、纠正关系和补充内容。参考 `IST501A_Final_Concept_Map_v4.html` 的主题分区、有向连线、中英文搜索、考题路线导览和逐项学习大纲。保留教师明确表述与 AI 推断的区别，考试范围、证据、重要性与掌握度各自独立。参考文件只说明交互和结构，禁止套用其中的课程结论。此项未在第一批实现。

- Materials 最左侧提供 This week。用本机周一至周日的日历周核对 Canvas 日期和同模块资料，测试无日期、周界、重复文件、独立测验、空周、跨课切换、窄屏等宽标签及返回全部资料。

- Materials 验收覆盖同用途附件合并、跨用途独立入口、模块直接条目、不可读的父页面、按文件名搜索、格式筛选和引用定位。仅在存在已确认的页面装饰素材时提供显示选项，默认隐藏。所有视图按可见条目计算数量，原件和分类记录保留。

- Courses 作为统一选课入口，课程标识显示在课程页标题上方。选课后直接进入对应资料库，不携带前一门课的筛选和引用。核对 Canvas 目录不可读与具体链接失败的区别。覆盖同课正文直接链接的页面、旧地址去重、讨论主题、内嵌图片和跨课程拒绝，重复同步保留人工归类及证据位置。

- Materials 页头只核对数量与同步日期。目录受限和失效链接均不触发全局提示。仅在原文标注不可用的链接与图片，网络、授权、限流或服务故障导致同步失败时才提醒，恢复后清除。提交视图单独核对检查时间。同步失败保留现有资料，不重复显示技术统计。预览操作同排，移除手动全屏与 Saved page，保留本地原件、附件与引用返回。按需从 By purpose → Manage 管理二级分类、申请建议及查看撤销记录。只有待审时显示 Review suggestions。

- Materials 保留用途、模块、提交和全部资料四个视图，按课程提供适用入口。普通资料最多四个筛选条件，分别是 Canvas 类型、文件格式、提交状态和截止日期。提交视图最多两个条件，分别是截止日期和提交方式。用目录选择提交状态。核对无选项的课程、未提交与缺交的区分、跨视图日期保留和不可见条件清除。检查旧链接和会话回退、已保存文本与引用、文件上传、各视图计数、清空筛选保留搜索词、移动端四标签点击和键盘导航。移除独立类型视图、粘贴表单及重复操作。提交视图局部刷新，其余视图保留完整同步。

- 所有资料都须有一级用途。每次筛选后，在每个一级组内检查有匹配项的已保存二级分类数量。零个或一个时直接打开整组。两个及以上时，子项须互斥且覆盖整组。只归到一级的资料按实际活动或来源分列。检查新同步、人工锁定、待审、撤销和无模型时的分类，核对入口数量、来源 ID、跨页结果和失效选择回退。

- 0031 将 Syllabus 加入七个预设一级组并固定在首位。核对同课 Canvas 大纲与直接引用的文件，检查缺大纲、重复引用、跨课隔离、人工覆盖和空组。By purpose 在左栏内单组展开，子项紧随各自父项。验收四种宽度的缩进、行高、计数、展开收起、键盘与返回定位。这个例外仅适用于分类导航。清单、文件和正文独立浏览。

- Materials 用途目录分两级验收。0029 增加课程分类所属的一级组，0030 允许单独选择一级并恢复历史选择。核对既有归属、人工锁和待审记录。用三门课检查一级数量之和、唯一来源和跨组细分，再验证二级筛选、原始类型、提交记录和引用返回。模型只对真实需要的细分提出建议，允许保持现状或仅建议一级。新提示的真实验证须另行获得授权。

- Materials 的课程分类按四步验收。先以 0028 保留已有学习分类并核对来源总数。再验证课程内新建、改名、锁定和撤销，以及更新 Canvas 原文后归属不变。随后检查显式授权、标题或正文变更、增量建议、无效结果拒绝及人工审核。最后用三种屏宽复查 `04_materials.png` 对应页面的学习用途、模块及关联附件、来源类型、提交状态和全量列表。交叉筛选时核对提交与评分依据、无需线上提交的活动、待审核计数和别名去重。模型关闭时必须能手工整理。独立记录真实模型与合成响应的验收状态，见 [Materials 验收记录](qa/materials-library.md)。

- Materials 改版先核对多门课程中实际出现的活动类型、提交方式、评分方式、提交证据、文件可用性及相互矛盾的情况。阅读、课堂活动、预约与需提交的作业分别验证。保留原文依据，核对课程下不同入口的结果和别名去重。详见 [Materials 验收记录](qa/materials-library.md)。

- 所有页面先检查同类短信息能否在实际容器内排成一行。禁止固定堆叠。先去掉重复信息，把全局时间移到对应层级，再按真实剩余空间换行。每次检查桌面、平板和手机上的行数、可读性、溢出与点击区域。
- Materials 的 Canvas 验收增加公告原生附件、模块直接可访问页面、Word、演示稿、表格和图片。区分已保存原件与可提取正文。按提交方式和日期查看作业，核验已评分但无提交时间、缺交、免交、无需在线提交以及未能核实的情况。仅刷新提交状态不得下载课程文件或学生作品。证据见 [资料库验证记录](qa/materials-library.md)。

**状态：用户已批准按阶段实施；各 Phase 仍须逐项验收。** 版本依据：v0.5 设计包、v0.4 UI 原型、用户本轮要求及 `ui-reference/` 已渲染截图。本文的设计目标不表示应用已实现、外部集成已验证或数据库性能已测量。

当前实施与实测证据见 [Phase 0 记录](qa/phase-0.md)。该阶段仍在进行，后续 Phase 未据此自动通过。

## 1. 依据、优先级与已核实范围

- 约束优先级：用户当前请求与根目录 [AGENTS.md](AGENTS.md) → [设计规范](Copy_Your_Professor_DESIGN_v0.5.md)、根目录 [FRONTEND_ACCEPTANCE.md](FRONTEND_ACCEPTANCE.md) 与 [功能/技术 Prompt](Copy_Your_Professor_Codex_Design_Prompt_v0.5.md) → [v0.4 产品原型](Copy_Your_Professor_Prototype_v0.4.html)、[UI 参考包](ui-reference/README.md) 与 [IST501A 原始知识图](IST501A_Final_Concept_Map_v4.html) → 外部参考。根目录验收文档先由用户指定的桌面文件原样复制；本次根据用户明确要求补入截图映射。
- 核心工作：**Study what your professor values. Understand how your professor reasons. Answer according to what your course expects.** 每项推荐都须交代课程依据、学习缺口和下一步。原始资料、教师可核实陈述、系统推断、学生作品、AI 生成文本分开标记。
- 技术：本机单用户；React + TypeScript + Vite、FastAPI + Pydantic、PostgreSQL + SQLAlchemy 2.x + psycopg 3 + Alembic、本地原始文件；REST 为主，实时音频按需要使用 WebSocket，状态推送可用 SSE。Canvas 只读。无账号、微服务、队列集群、图数据库或默认向量数据库。
- **LLM 接入：**普通文字分析与回答优先使用本机已安装的 Codex/Claude **官方非交互 CLI**；如改用 API，则 `llm.py` 必须使用对应厂商官方原生 SDK。不得手搓 HTTP 请求、响应解析或伪造官方接口。CLI 是否使用现有登录、额度、隐私路径须实测并清楚提示；保持结构化输出、超时/取消和错误状态真实可见。本机 CLI 启动不等于离线推理，也不提供可复用的桌面听写接口。录音先经独立 ASR 转成文字，再交给 Codex/Claude；只有用户启用实时翻译时才接入本地**翻译**模型。Phase 0 的 Ollama 官方客户端仅为可行性试验，不能因此替换正式文字 Provider。
- 原型来源检查：v0.4 包含 12 个导航视图和 IST501A 53 个概念、79 条有向关系、6 个逻辑组、7 条路线；示例状态只留在浏览器会话。IST603 仅演示作业流。源代码中的 `go`、`render`、`graph4`、`live4`、`assignments` 等和知识图的 `D3/N/E/TIER/PRE/COLS/TOURS` 已检查；不能据此宣称完成浏览器操作或原始课程事实核验。
- **原型浏览器限制与新基准：**浏览器工具拒绝打开本地 `file://` 原型，并禁止绕过。用户随后提供了 [README](ui-reference/README.md) 和 38 张原始 HTML 的 Chromium 渲染 PNG；已逐张查看。这些图是**正式前端视觉验收基准**，与原型源码共同定义布局与交互状态。没有亲自在浏览器逐页点击原型，不能声称该步骤完成。实际 React 页面仍必须在环境允许的浏览器中操作、截图并与对应 PNG 目视对比；如实际页面也无法被允许的工具检查，标记 `BLOCKED`，不得宣称视觉验收通过。

## 2. 推荐顺序与阶段关系

先建立可信的来源和一个小的学习闭环，再接 Canvas；随后共享知识模型与教授证据，尽早接课堂；考核计划、练习、作业接在可追溯的证据层之后。Phase 0 的音频/Provider 可行性检查不作为“实时课堂完成”的替代。各阶段均产生可运行的真实功能；页面可按阶段验收范围标记 `PASS`，未进入当前阶段的能力标记 `DEFERRED`，不得称整页最终完成。

```text
0 基座与课堂技术验证
  └─1 本地课程→来源→概念→一次回忆/记录（最小纵向闭环）
      ├─2 Canvas 只读预览/增量同步
      └─3 证据、教授模型、完整图谱与路线
          ├─4 实时课堂→课后候选→教授模型（依赖 0 的验证）
          └─5 考核范围、Today 与有预算的计划
              └─6 Study/Practice、评分、掌握与复习反馈
      └─7 Materials 作业要求→参考资料→离线包
  └─8 模拟考试、全流程回归与设计收口（依赖 2–7）
```

### Phase 0 — 可运行基座、设计系统和可行性门槛

- **目标与小任务：**建立最小前后端、PostgreSQL 连接与 Alembic；明确 API 错误/分页格式、课程 ID 传递；先从原型提取 token、字号、间距、app shell、面板、列表/表格、标签、来源 inspector、表单、焦点/空错状态规范。单独用**已获准或合成音频**验证 Windows 采集 → 分块 ASR → partial/final → 一次结构化 Provider 响应的技术路径，并记录真实延迟、失败、设备条件。验证一个低延迟 Provider；CLI 能否承担实时任务由实测决定。
- **前端：**可启动的壳层、可创建课程的真实空状态与 Settings 的安全配置状态；保留原型 225px 侧栏和信息密度。此阶段 UI 仅声称基座可用，功能入口按阶段状态清楚说明，不能造假成功。
- **后端/DB/API：**`course`、`local_setting`（只保存非敏感偏好）及 Alembic 初始迁移；`GET /health`、`GET/POST /courses`、`GET/PUT /settings`、`POST /settings/providers/test` 的最小契约。凭证只在后端本机环境/安全存储，不回传原值。技术验证音频数据与正式表分离，若保留需显式标记合成。
- **依赖/风险：**依赖本机 PostgreSQL、浏览器原型访问条件、Windows 音频设备与获准音频；ASR 及 CLI 实测延迟可能不适合实时回答。先确定音频输入和权限提示，再承诺课堂实现方案。
- **可运行交付与验收：**`frontend`/`backend` 启动后能创建、重开一门空课程；数据库重启后课程仍在。设计系统有对照清单。技术验证报告记录设备、样本、Provider、partial/final 与首个可用回答时延及失败，而不宣称固定“几秒”。前端 1440×900、1024×768、390×844 的壳层截图和操作须在允许的浏览器环境完成。TypeScript typecheck/build、FastAPI smoke、PostgreSQL 迁移往返测试通过。

### Phase 1 — 本地材料到一次真实学习记录

- **目标与小任务：**手动建课程；上传 PDF 或文本文件；保存原件、状态和解析段落；打开真实页/段落锚点；人工创建或修正一个来源支持的概念；从概念进入 Study，提交一次简短回忆并在 Today 看到后续动作。把 L0 与用户自评/已提交答题分开，先不声称 AI 已评分。
- **前端：**Courses、Materials 清单/筛选/详情/原文、Knowledge 的概念详情初版、Study/Practice 的限定单概念流、Today 的第一条真实任务。每个入口都可用，未完成的图谱/正式评分功能显式分期。
- **后端/DB/API：**新增 `material`、`source_passage`、`processing_run`、`knowledge_point`、`practice_attempt`、`study_task`；原文件在 `data/`，passage 保存真实 locator 与版本。`POST /courses/{id}/materials`、`GET /courses/{id}/materials`、`GET /courses/{id}/materials/{id}`、`GET /courses/{id}/passages/{id}`、`POST/PATCH /courses/{id}/concepts`、`POST /courses/{id}/attempts`、`GET /today`。PDF 页序和印刷页号不能混写。
- **依赖/风险：**依赖 Phase 0。扫描 PDF 可能无文本，标记 `needs_ocr`；解析失败保留原件和错误。用户手工标注来源是真实闭环，模型自动抽取留到 Phase 3。
- **可运行交付与验收：**导入一份授权测试 PDF/文本，定位到确切段落，建一概念，写入答题，重启后记录与 Today 任务存在；切换两门课不泄漏数据。测试空文档/解析失败、真实 PostgreSQL FK/唯一约束、列表 10/100 行 SQL 计数无逐行增长；对检索与列表运行代表性只读 `EXPLAIN (ANALYZE, BUFFERS)`。

### Phase 2 — Canvas 只读连接、预览与幂等同步

- **目标与小任务：**本机配置 base URL/PAT 并验证；拉取可访问课程；选择课程、预览模块/周与资源量；显式授权同步；分页拉取 syllabus、modules/items、files/pages、assignments、announcements、可读 quiz 元信息；下载可合法获取文件，保留不可得外链与 `needs_access`；重复同步仅处理变化。真实学校凭证未提供时用标记明确的 Canvas API fixture 验证接口，不称真实连接已通过。
- **前端：**Settings 连接测试/失败、Courses 选择与导入态、Materials 预览/同步进度/部分失败/手工补充；同一资源在不同模块的位置都显示。大媒体先让用户选择。
- **后端/DB/API：**新增 `course_module`、`module_item`（关联 material）、`canvas_resource` 映射或 material 的稳定外部 ID、`sync_run`、`assessment_event` 的导入字段。`POST /canvas/test`、`GET /canvas/courses`、`GET /canvas/courses/{external_id}/preview`、`POST /courses/{id}/sync`、`GET /courses/{id}/sync/{run_id}`、`POST /courses/{id}/sync/{run_id}/retry`；用 `(course_id, source_type, external_id)` 唯一约束和版本/hash upsert。严格遵循 Canvas `Link` 分页和学生访问权限。
- **依赖/风险：**依赖 Phase 1；学校可能禁用 PAT、限制 endpoint/文件，LTI/Studio/Panopto 不等于可下载；不同 module 引用相同文件。多用户使用时必须重新设计 OAuth，当前不扩展。
- **可运行交付与验收：**预览 → 同步 → 打开资料/原始 Canvas 链接；再同步无重复 material，module 引用仍在，已有概念/答题不被覆盖；403/锁定/过期 URL 呈现准确状态。对同步 upsert、分页、失败重试和 PostgreSQL 查询/写入批量行为做集成测试；记录真实学校集成是否做过。

### Phase 3 — 共享证据、Professor Lens 与完整知识图

- **目标与小任务：**先建统一证据分类/验证状态；把材料段落转成**候选**概念、关系、教学信号，允许编辑/采纳/拒绝；保留稳定 ID 与人工修订。建通用有向图与分组、Map/Outline/route focus、搜索/筛选/节点 inspector/来源跳转；IST501A 53/79/6/7 作为**未核原件的参考 fixture**验证数据结构，其他课程用自身分组。
- **前端：**Professor Lens 的推理方式、答案要求、证据登记及候选收件箱；Knowledge 的逻辑列图、可读方向/关系标签、缩放平移、选中邻居、路线逐步导览、outline 与详情同步。原型的来源缺失提示必须保留。修改关系、证据和分组须有真实保存。
- **后端/DB/API：**新增 `evidence_record`（passage FK、原文类型、speaker/verification、日期）、`knowledge_relation`、`relation_evidence`、`reasoning_route`/`route_step`、`professor_signal`、`candidate_change`。`topic_evidence` 需要先有 Phase 5 的 `exam_topic`，在 Phase 5 建表并加 FK；Phase 3 保留可复用的 evidence ID。`GET /courses/{id}/graph` 一次返回有界节点/边/组/路线摘要；`GET/PATCH /courses/{id}/concepts/{id}`、关系 CRUD、路线 CRUD、`GET /courses/{id}/lens`、候选 review API、`GET /courses/{id}/evidence/{id}`。来源定位须能回到 passage/原文件。
- **依赖/风险：**依赖 Phase 1，可利用 Phase 2 资料；图形拥挤、边标签可读性、自动抽取误判和不同课程结构不能写死。只把真实 `prerequisite` 用于先修排序，其余有向边保留本意。自动提取一次失败不影响原始资料。
- **可运行交付与验收：**在独立课程添加两个概念和有向关系、来源与路线；Map/Outline/Study 使用相同 ID；接受/拒绝候选后状态持久，重处理不覆盖人工编辑。IST501A fixture 的数量完整；实际缩放时能看清节点与关系；图谱 SQL 10/100 节点（在合理批量下）无逐节点往返，检查复杂 join 的执行计划与返回体积。

### Phase 4 — 获准课堂的即时理解和课后证据闭环

- **目标与小任务：**根据 Phase 0 实测选定浏览器麦克风或本地采集；明确录音/外发许可与 `Captions only`、`Discussion support`。课堂音频先由独立 ASR 转写；Codex/Claude 应用内听写不是可直接复用的后端 API。默认本地 ASR 只负责识别原语音，不默认做翻译；若用户另行允许音频外发/API 费用，再用 **OpenAI 官方实时转写 API** 与本地 ASR 对同一批获准样本实测英语课堂术语、延迟和成本。普通转写后文字推理优先使用已安装的 Codex/Claude 官方非交互 CLI；只有启用实时翻译时才接入本地翻译模型。实现 Start/Pause/Resume/End、分块 partial/final、稳定问题识别、短英文回答与中文理解、展开推理、固定问题、Focus mode；失败时字幕/转录不中断；课后将 finalized transcript 与时间戳入库，产生可逐条审核的候选并链接 Lens/Knowledge。
- **前端：**原型独立双栏与 20–26px 问题/短答案、可见计时/录音/Provider 状态、随时可达的暂停和结束。无音频、未许可、字幕模式、Provider 超时、说话人不确定、课后审核都有可操作状态。同一课堂内自动区分匿名 Speaker 1/2 等编号，明确标记自动估计；短语音、混合说话或模型失败时显示不确定，不推断教授/学生身份。模拟输入始终显著标记。
- **后端/DB/API：**新增 `lecture_session`、`transcript_segment`（或复用带时间轴的 passage）、`discussion_question`、候选 evidence。`POST /courses/{id}/lectures`、`POST /lectures/{id}/pause|resume|end`、`GET /lectures/{id}`、`GET /lectures/{id}/segments`；音频 WebSocket 传 chunk/序号，事件返回 partial/final、question、answer、failure。用户追加要求的本地匿名说话人区分使用独立声纹模型；同一课堂的临时声纹特征仅在运行/暂停期间保存在本地 PostgreSQL，结束即清除，转写编号继续保留。默认不保留原始录音，因此当前没有录音文件可供删除；若将来明确授权保存音频，再实现 `DELETE /lectures/{id}/recording`。不得在 ASR/LLM/CLI 等待中保持 DB transaction；限制缓冲队列，旧问题结果不得覆盖新问题。
- **依赖/风险：**依赖 Phase 0 可行性及 Phase 3 course evidence；实际录音许可、设备质量、说话人识别、Provider 速度/费用。CLI 是本地启动器，可能向云端传文本；是否用于实时由真实测量决定。
- **可运行交付与验收：**用获准或合成音频走一轮，finalized 时间戳保存；字幕模式不产生新答案；暂停/超时/恢复后 transcript 不丢，课后候选经采纳才进入 Lens，AI 建议不成为教师引述。检查浏览器控制和 1024px 双栏/降级，记录 ASR/首答实测和未测真实课堂条件。PostgreSQL transcript 10/100 段读取无 N+1。

### Phase 5 — 考核范围、优先级与 Today 计划

- **目标与小任务：**创建/导入考试，记录日期、范围、题型、允许资料及来源/未知；按考核关联知识点 scope、importance、证据等级、人工覆盖；实现有理由、时间有上限的计划并在 Today 排列跨课程任务。明确排除优先于强调，未知掌握排诊断，完成阅读不变更 mastery。
- **前端：**Exam Prep 的 assessment selector、范围/证据/重要性/掌握分栏、筛选与证据 inspector、路线列表、预算滑块/输入和重排结果；Today 的当前目标、分钟数、原因、Start/完成/跳过及次要课程任务。无考试日期和未确认题型时明确显示未知。
- **后端/DB/API：**扩展 `assessment_event`；新增 `exam_topic`（`assessment_id,point_id` 唯一）、`study_plan`/`study_task`、人工覆盖历史；`GET/PATCH /courses/{id}/assessments`、`GET/PATCH /assessments/{id}/topics`、`POST /assessments/{id}/plan`、`GET /today`、`PATCH /tasks/{id}`。计划计算在服务层用确定性规则和预取的批量数据完成。
- **依赖/风险：**依赖 Phase 3；来源冲突、考试规则不全、时长估计误差。不得生成考题命中率或成绩预测；已确认排除不能被 LLM 覆盖。
- **可运行交付与验收：**更改预算/范围后计划重算且总分钟≤预算；用户覆盖留来源和旧值；跨课程 Today 任务不串课。未知 mastery 给诊断；标记任务完成不升级 mastery。考核表/Today 的 10/100 行 SQL 回归，计划复杂聚合执行计划检查。

### Phase 6 — Study/Practice 的可信掌握与复习反馈

- **目标与小任务：**Study 的 What/Why/Example/English、课程 framing/原文并列、概念跳转；生成并校验 recall、比较、案例和多节点路线题；学生提交后才显示 rubric/参考答案；逐步骤反馈、错误原因、异议/自评区分；基于多次相应层级答题证据更新 L0–L4，产生下一次复习任务。
- **前端：**阅读/原文 split、中文辅助与英文术语、作答工作区、提交/反馈/历史/错题、路线步骤。进入和返回保留 course/concept/assessment 上下文；学习卡片和 AI 草稿不显示为已掌握。
- **后端/DB/API：**新增 `practice_question`、`rubric_item`（简单 JSON 可行）、`practice_attempt` 评分记录、`topic_mastery`、`mistake`、route readiness。`POST /courses/{id}/questions/generate`、`GET /courses/{id}/questions`、`POST /questions/{id}/attempts`、`GET /courses/{id}/attempts`、`GET /courses/{id}/mastery`、`POST /attempts/{id}/review`。生成/评分调用前后短事务；证据不足的题拒发或标注，评分依据引用可打开。
- **依赖/风险：**依赖 3、5；AI 评分不稳定、错题来源、一次选择题不能升到 L4。先用可解释的 1/3/7/16/35 天规则，FSRS 待有必要再评估。
- **可运行交付与验收：**完整教授信号→来源→概念→Study→路线题→提交→缺口→Today 更新；刷新/重启后答题和误区仍在；对评分错误可人工反馈，不自动抹去历史。做相应题型/无证据/Provider 中断测试，浏览器确保提交前不泄答案。Practice 历史 10/100 行无 N+1。

### Phase 7 — 在 Materials 管理作业资料

- 直接在资料详情阅读要求，按周、模块、用途和提交状态查找。保留 Canvas 原文入口。独立写作页、手工来源选择和版本管理已退出产品，旧截图仅供历史查阅。
- 使用现有 `assessment_event`、`canvas_resource`、`material`、`reference_pack` 和资料下的 references、references/archive 接口。保留历史草稿表。旧书签转入 Materials。
- 验收覆盖跨课程隔离、AI 使用许可、无模型导出、查找和复用资料、缺失原件、完整作业要求与可用评分表、ZIP 原件和三种宽度的键盘操作。写作在外部工具完成，提交留在 Canvas。

### Phase 8 — 模拟考试与整体交付门槛

- **目标与小任务：**基于**已确认或用户自设**规则组卷、作答、提交、逐题/知识点反馈与错题复测；补齐无障碍/响应式与跨页状态；执行五条端到端验收旅程，修正回归。用户追加的 Phase 4 匿名说话人区分纳入本轮；高复杂 PDF 排版、跨段精细说话人时间轴、pgvector、FSRS、OAuth 多用户均不属此轮默认范围。
- **前端：**Exam Prep 进入模拟考试，明确计时/题型来源；答题状态恢复、提交后反馈，完整跨页来源跳转。十二页最终视觉和交互复核。
- **后端/DB/API：**可复用 `assessment_event`、`practice_question`、`practice_attempt`，仅增加必要 `mock_exam_run`/题目快照；`POST /assessments/{id}/mock-exams`、`GET/PATCH /mock-exams/{id}`、`POST /mock-exams/{id}/submit`。题目和 rubric 快照避免来源更新后改变历史评分依据。
- **依赖/风险：**依赖 2–7；若外部 Canvas/课堂授权缺失，fixture 流程可通过，但外部连接必须列为 `UNVERIFIED`，不可称完成真实集成。
- **可运行交付与验收：**下述五条完整旅程在真实前后端及 PostgreSQL 完成；重启与增量同步不破坏历史；目标视口截图、交互、控制台/网络/SQL 证据齐全。所有阶段内承诺的页面、API、测试满足 [前端验收](FRONTEND_ACCEPTANCE.md) 和本计划后方的 DB 门槛。

## 3. 数据契约与查询预算（设计目标，未实测）

`course` 是所有课程数据的边界；`source_passage(material_id, locator_kind, locator_value, version_hash)` 链到原文件；`evidence_record(passage_id, claim_kind, speaker, verification)` 保存原文与证据属性；知识点、关系、路线、`exam_topic`、Lens、Practice、作业参考资料都引用 evidence ID 或 passage ID。教师直接引述只从可核实 passage 和明确 speaker 产生；导入的原图信号仍标记 `reference_needs_review`。`assessment_event` 同时承载考试与作业共通时间/规则字段；旧作业草稿表仅保留历史数据。`topic_mastery` 与 self-review、route readiness、`exam_topic.importance` 相互独立。原文改版时保留旧 passage/version 和历史引用，并标记过期，不能清空答题。

| 路由组 | 读取形状与上限 | 初始索引/约束 | 设计 SQL 预算/检查 |
|---|---|---|---|
| Today | course 范围内集合计数、近期 assessment/task 聚合；列表默认 50、最大 100 | `(course_id,due_at)`、`(course_id,status)` | 每页目标≤6 次；10/100 行不逐行增长 |
| Materials/搜索 | module+item 批量、material 投影、状态/类型/关键词过滤；详情按需 passage | `material(course_id,status)`、`(course_id,source_type,external_id)` 唯一、`source_passage(material_id,locator_kind)`；全文索引按语言验证 | 列表目标≤5；搜索/复杂 join 检查计划与 payload |
| Professor Lens | signal/evidence/passage 元数据按页批量，原文详情按需 | `evidence_record(course_id,claim_kind)`、passage FK、`professor_signal(course_id,status)` | 列表目标≤5；严禁每信号查一次 passage |
| Knowledge Map | 有界课程图 nodes/edges/routes 分批定量读取，不逐节点加载详情 | `knowledge_point(course_id,group_id)`、edge source/target FK 索引、route `(course_id,status)` | 图目标≤5；10/100 节点和 53/79 fixture 检查行数、字节与计划 |
| Exam Prep | assessment→exam_topic 与 evidence 汇总的 set-based 查询；分页 50/100 | `exam_topic(assessment_id,point_id)` 唯一、`(assessment_id,scope,importance)` | 目标≤6；不在 Python 中全量排序/计数 |
| Practice / 作业资料 | 练习历史只取摘要，作业按需读取清单和原件 | `practice_attempt(course_id,created_at,id)`、`reference_pack(material_id)` | 10/100 记录无线性 SQL 增长 |
| Transcript | `(lecture_id,start_ms,id)` 分页；实时仅增量事件 | 对应复合索引与 segment ID | 10/100 段无逐段查询，慢 LLM 不占 DB transaction |

预算是预期上限而非已验证结果；只为真实查询模式建索引。关键 DB 路由的 PostgreSQL 集成测试须覆盖完整 HTTP 响应及 Pydantic 序列化，以新 session 记录 SQL 次数，对比 10 与 100 行（同页/同批条件）；用 `raiseload("*")` 在选定读路径抓隐式加载。复杂聚合、搜索、慢查询在代表性测试库运行只读 `EXPLAIN (ANALYZE, BUFFERS)`，检查实际行数、loops、排序与 buffer；记录真实值，不能以“只有一条 SQL”代替效率。Canvas、ASR、模型与解析调用均不持有 DB transaction。前端避免每卡、每节点请求；列表只取摘要，详情按需，切课取消旧响应。

## 4. 前端设计强制门槛

所有阶段执行 [大数据浏览规则](FRONTEND_ACCEPTANCE.md#2-non-negotiable-frontend-quality-rules)。随数据量增长的列表和长正文禁止折叠展开或行内追加。Materials 的用途、模块目录与分页清单共用稳定高度的区域，阅读详情独立滚动。验收覆盖大数据、长内容、末页、返回定位和窄屏操作。

每个阶段都执行滚动导航名称与动效检查。以同组长短名称混排测量行高、横向标签宽度、图标和计数位置，检查选中前后、全名访问、跨课程切换与减少动态效果。使用 `shared/ui/indicators.css` 和 `shared/ui/motion.css`。只用短标题检查、标题撑高行或挤走操作均不得验收。

[HTML Prototype](Copy_Your_Professor_Prototype_v0.4.html)、[DESIGN](Copy_Your_Professor_DESIGN_v0.5.md) 和 [已渲染 UI 参考包](ui-reference/README.md) 是正式实现基准，**不是可自由替换的灵感图**。正式实现前逐页查看对应 PNG 与 HTML 事件/状态源码；若获准的浏览器可以打开原型，再实操补充。先建立 Design System 和共享组件，再写页面。不得擅自简化布局、信息层次、组件、知识图谱或交互；不得套通用 Dashboard。大量 placeholder/mock/空按钮不能掩盖当期未完功能。每页必须启动真实前端、实际操作并按参考尺寸在 1440×900、1024×768、390×844 截图；与**等价状态**参考图目视比较，主动修正布局、字体、配色、间距、密度及交互差异并重拍。使用相关 Design Skills 做有记录的视觉、交互和可访问性检查。只有功能、交互、视觉都过 [FRONTEND_ACCEPTANCE.md](FRONTEND_ACCEPTANCE.md) 才可标记完成；浏览器安全策略若阻止实际页面检查则记 `BLOCKED`，不得绕过或报 `PASS`。

### 逐页面截图映射与验收重点

以下 PNG 已逐张查看，包括 [总览图](ui-reference/00_overview_contact_sheet.png)。原型内容属示例/模拟；实现时比较**结构和等价状态**，使用真实课程数据或显著标记的 fixture。长页截图用于验证折叠下方内容，不要求复制截图拼接产生的重复侧栏。

| 页面 / 阶段 | 正式参考截图 | 页面完成时必须对照的状态与标准 |
|---|---|---|
| Today / 1、5、8 | [01](ui-reference/01_today.png)、[1024](ui-reference/13a_today_1024.png)、[390](ui-reference/14a_today_390.png) | 有计划时核对任务、证据、预算及操作。无计划时提供本周资料入口，不推断当前没有作业 |
| Courses / 0、2 | [02](ui-reference/02_courses.png) | 三列/响应式课程选择、手工建课后进入资料库，Canvas 导入在 Settings；空状态和切课隔离 |
| Materials / 1、2 | [04](ui-reference/04_materials.png) | 同步摘要、用途和模块目录、来源类型与格式筛选、分页列表与独立阅读区。宽屏单项分类省略重复列表，手机单独预览。访问限制在对应条目说明。PDF 仅显示文件信息和打开本地原件的主按钮，禁止内嵌抽取文本及其分页。知识点创建和原文选段由 Knowledge 负责，PDF 引用按实际页序打开原件。 |
| Professor Lens / 3、4 | [05](ui-reference/05_professor.png)、[E3/长页](ui-reference/05b_professor_e3.png)、[课后 inbox](ui-reference/10g_professor_after_class_inbox.png) | 教学推理/答案期待/证据表与 inspector；E3 筛选、来源与候选审核，不把推断当引述 |
| Knowledge / 3、8 | [路线](ui-reference/06_knowledge_route.png)、[全图](ui-reference/06b_knowledge_full_map.png)、[大纲](ui-reference/06c_knowledge_outline.png)、[原图](ui-reference/06d_knowledge_original_reference.png)、[E3](ui-reference/06e_knowledge_e3_filter.png)、[1024](ui-reference/13b_knowledge_1024.png)、[390](ui-reference/14b_knowledge_390.png) | 逻辑列、有向边、路线步进、缩放、搜索/筛选、共享节点 ID 与 inspector；图内可滚动，不能以普通列表替代 |
| Live Classroom / 4 | [空闲](ui-reference/10_live_idle.png)、[问答](ui-reference/10b_live_question_answer.png)、[展开](ui-reference/10c_live_reasoning.png)、[Focus](ui-reference/10d_live_focus_mode.png)、[字幕](ui-reference/10e_live_captions_only.png)、[结束](ui-reference/10f_live_after_class.png)、[1024](ui-reference/13c_live_1024.png) | 双栏文字尺寸、录音/Provider 状态、暂停/结束始终可达；字幕模式禁答、失败保留转录、课后候选 |
| Exam Prep / 5、8 | [07](ui-reference/07_exam_prep.png)、[长页](ui-reference/07b_exam_prep_full.png) | 左考核表与路线、右预算计划/设置；范围/证据/掌握分列，预算重算与原文可查 |
| Study / 1、6 | [08](ui-reference/08_study.png) | 左概念分层阅读、右教授证据/关联概念/学习记录；双语字号、来源与自评区分 |
| Practice / 1、6 | [作答前](ui-reference/09_practice_question.png)、[rubric](ui-reference/09b_practice_rubric.png) | 先答后显示步骤 rubric，右历史；真实提交、错因、复测和 mastery 规则 |
| Settings / 0、2、4 | [12](ui-reference/12_settings.png) | Canvas 连接、预览、添加和同步，失败时仅一个重试入口。本机 CLI 可用性检查不运行模型，凭证不外露 |

## 5. 端到端最终旅程

1. **教授导向复习：**IST501A fixture → 信号→原文→同一 concept ID→Study→路线题→提交→步骤反馈→Today 改变；自评与 model-assessed mastery 分开。
2. **课堂：**获准/合成音频→分段→稳定问题→许可模式短回答→字幕模式禁答→暂停恢复/结束→候选审核→Lens；Provider 失败后 transcript 不丢。
3. **Canvas：**本机连接测试→课程预览→同步→原件/定位→受限视频回退→重复同步无重复且不覆盖学习记录。无真实凭证时只报告 fixture 测试。
4. **作业资料** 从 Materials 查看要求、提交状态和评分标准，按许可查找跨周资料，验证 ZIP 离线阅读、刷新和切课隔离。
5. **考核：**选择 assessment→范围/证据→预算→计划重算→练习→新推荐；明确排除胜过强调，未知掌握安排诊断，时间不超预算。

## 6. 开源参考矩阵（2026-12-11 检查；仅为选择性借鉴）

| 项目/可核路径 | 已确认功能与借鉴点 | 复用判断/许可 | MVP |
|---|---|---|---|
| [Claude Study Agent `.claude/skills/{ingest,learn,quiz,exam,today}/SKILL.md`](https://github.com/dymchenkko/claude-study-agent/tree/main/.claude/skills)、[`.tools/planner.py`](https://github.com/dymchenkko/claude-study-agent/blob/main/.tools/planner.py) | 来源引用、短学习任务、错误复测、1/3/7/16/35 天复习及 deadline 计划；README 与目录已核 | [MIT](https://github.com/dymchenkko/claude-study-agent/blob/main/LICENSE)；可借规则和测试思路，CLI/文件夹架构不直接移植；若复制具体代码须保留许可 | 是，独立实现 |
| [DeepTutor 架构说明](https://github.com/HKUDS/DeepTutor/blob/main/docs-for-dev/ARCHITECTURE.md)、[`deeptutor/api/routers/question.py`](https://github.com/HKUDS/DeepTutor/blob/main/deeptutor/api/routers/question.py) | FastAPI/前端分界、知识库问答与引用/题目组织；目录和架构说明已核 | [Apache-2.0](https://github.com/HKUDS/DeepTutor/blob/main/LICENSE)；仅借 API/引用组织，不搬大型 agent runtime，复用代码须保存 NOTICE/版权 | 有限借鉴 |
| [Aula Canvas client](https://github.com/luumlabs/aula/blob/main/src/main/services/canvas/client.ts)、[citation](https://github.com/luumlabs/aula/blob/main/src/engine/assistant/citations.ts)、[renderer shell](https://github.com/luumlabs/aula/tree/main/src/renderer/src/app/shell) | Canvas 导入、课程/引用/学习计划的产品交互；README、文件路径与许可已核，具体调用须以后续源码审查为准 | [AGPL-3.0-only](https://github.com/luumlabs/aula/blob/main/LICENSE.md)；本项目独立实现，不复制源码/素材 | 借产品行为 |
| [PageLM transcriber](https://github.com/CaviraOSS/PageLM/blob/main/backend/src/services/transcriber/index.ts)、[Quiz UI](https://github.com/CaviraOSS/PageLM/tree/main/frontend/src/components/Quiz) | 转录/练习界面的可选对照；与本产品课程证据核心不完全重合 | [CaviraOSS Community License](https://github.com/CaviraOSS/PageLM/blob/main/LICENSE.md) 对商业用途有限制；不复用代码 | 非必要 |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper/tree/master/faster_whisper)、[WhisperLive client/server](https://github.com/collabora/WhisperLive/tree/main/whisper_live) | 前者离线分块转录，后者近实时 WebSocket 分段方案；Windows 质量/延迟仍须本机实测 | 两者仓库均 [MIT](https://github.com/SYSTRAN/faster-whisper/blob/master/LICENSE)、[MIT](https://github.com/collabora/WhisperLive/blob/main/LICENSE)；优先小规模集成，核对模型权重和依赖许可 | Phase 0 验证后定 |

外部 Design Skills：[`pm-skills` 优先级框架](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/prioritization-frameworks/SKILL.md) 只用于梳理 JTBD/范围；[`ui-ux-pro-max` design-system](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/main/.claude/skills/design-system/SKILL.md) 辅助 token/UX；[`impeccable` SKILL](https://github.com/pbakaus/impeccable/blob/main/.agents/skills/impeccable/SKILL.md) 用于 critique/layout/typeset/audit 的人工审查；[`taste-skill`](https://github.com/Leonxlnx/taste-skill/blob/main/skills/taste-skill/SKILL.md) 检查模板化设计；[`anthropics/frontend-design`](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) 提供排版/视觉方向（本轮已读本机版本）；[`awesome-design-md`](https://github.com/VoltAgent/awesome-design-md) 仅看设计系统写法；[`web-design-guidelines`](https://github.com/vercel-labs/agent-skills/blob/main/skills/web-design-guidelines/SKILL.md) 做交互/无障碍检查（本轮已读本机版本）。这些不是对原型的替代，也没有在本轮安装/运行外部脚本或声称执行外部评分。许可分别以各仓库 LICENSE 为准；目前核对到 pm-skills、ui-ux-pro-max、taste-skill、awesome-design-md 为 MIT，impeccable 为 Apache-2.0，Anthropic frontend-design 子目录为 Apache-2.0，Vercel 仓库 README 声明 MIT。若未来复制规则/代码，先重新核对目标 revision 与附属许可。

## 7. 矛盾、遗漏和待决定项

| 发现 | 影响与建议 |
|---|---|
| v0.5 Prompt 一处建议先做 Live Classroom 技术验证，另一处建议先完成资料→知识→复习薄闭环 | 采用 Phase 0 **技术验证**，Phase 1 先做可追溯的最小学习闭环，Phase 4 接完整课堂。这样能较早暴露音频风险，也有真实课程证据可供课堂使用；不削减 Live 的 MVP 地位。 |
| v0.4 有 `Update map`、`Add manual course`、上传、部分设置和 rubric 检查等“设计动作”；IST603 除作业外无独立知识模型 | 正式页面中当期启用的操作必须有后端和持久状态，未实施能力明确 deferred；不得沿用原型中的假 toast 或样例分数。 |
| 原型 IST501A 的日期、E3/E2/E1、时间戳来自参考地图，未核对原始资料；CSS 有覆盖式历史规则，视觉只有最后规则生效 | fixture 保留 53/79/6/7 且显著标记未验证；设计系统以 DESIGN 的最终 token 和原型最后生效样式为准，正式实现逐屏目视复核，真实证据必须重新导入和定位。 |
| 有些文档把 E3 与明确纳入考试相近地描述；原型 `pre-midterm` 近似范围 | 将 **scope** 与证据等级拆开：E3 仅考试相关陈述，不自动等于 `in`；明确 `out` 优先，未知仍未知。 |
| “实时回答几秒内”与本机 ASR/CLI 速度、外发许可不确定 | Phase 0 记录实际端到端延迟和外发路径；选最快可获准 Provider，失败时字幕继续，不承诺未测时延。 |
| Canvas API 对 Studio/LTI/锁定资源、学生 quiz 读取权限不稳定 | 以官方 REST 只读权限和分页为准，预览/部分失败/合法手动导入是产品内正常路径，不绕过访问控制。 |
| 浏览器工具禁止打开本地原型，原先缺少可见的逐页视觉基线 | 用户已提供原始 HTML 的 38 张 Chromium 渲染截图并指定为正式视觉基准，已逐张查看；源码仍定义交互。不能声称亲自操作了原型。实际 React 页面必须用获准浏览器截图对比；若工具仍阻止则视觉验收 `BLOCKED`。 |

已获用户批准的实施默认：Phase 0 技术验证＋Phase 1 手工来源纵向闭环的顺序；Canvas PAT 仅供本人本机且学校允许时测试；课堂回答默认关闭直至明确许可；自动分析只产候选；英语 UI/练习，中文辅助解释；作业资料按 ZIP 导出。外部真实集成所需凭证、课堂录音许可、考试规则须届时由用户在本机提供/确认，不能从示例推断。
