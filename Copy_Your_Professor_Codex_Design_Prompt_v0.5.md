# Copy Your Professor v0.5 — Codex 产品与技术设计任务（第一阶段：只设计，不开发）

请作为我的产品设计师、系统架构师和全栈技术负责人，协助我设计一个个人使用的 AI 大学学习工作台，命名为 Copy Your Professor。**本轮只完成产品设计、交互设计和轻量技术方案，不要直接开始实现生产代码。** 我希望先确认功能、页面、交互和数据流，再授权你开始开发。

**先读取仓库根目录 `AGENTS.md` 并遵守其长期规则。** v0.5 只更新技术约束与开发质量要求，UI 仍以 v0.4 原型为准。PostgreSQL 为唯一应用数据库；数据库性能、产品原则和不过度工程化是强制约束，不因外部 Skill 或历史设计文档而改变。不要在本轮直接实现。

## 1. 产品目标与真实场景

我是一名大学/PhD 学生，课程里有 syllabus、教材、论文、PPT、作业、课堂录音、视频、考试通知、practice questions 等大量资料。我希望系统以整门课程为单位理解这些资料，辅助我从平时阅读、课程作业到期末复习，而不是做另一个只支持 PDF 问答的 RAG chatbot。产品定位为 professor-centered AI Academic Workspace，以特定课程的教授教学逻辑、考核要求为核心，目标是提高应试与课程学习效率，而非模仿真实人物、预测确定考题或替代学生。课堂实时理解、日常学习、作业与复习共享同一知识库与 Professor Lens。Hero: Learn what matters. Think like your professor. 用户在 IST501A 有英语课堂理解与 discussion 参与困难，因此 Live Classroom 是 MVP 核心入口。

第一个使用场景是 Research Methods（IST501A）。这门课需要阅读教材和论文，教授会在课堂讨论中提出案例和问题，考试会关注概念理解、方法论判断和案例应用。考试可能有明确范围、往年题型、允许携带的材料等要求。我的复习时间有限，希望系统告诉我：

- How can I complete coursework? 从 Canvas 获取真实作业要求、rubric、相关课件、阅读材料和以前作业，经用户确认的 AI 使用范围内，一键生成有证据的可编辑作业初稿、检查要求并导出。
- What should I learn? 从全部课程资料整理课程知识体系和知识点。
- What matters most? 根据考试范围、教授明确通知、课堂讲解、案例和问题、练习题与作业，分析考试相关性、重要性及其证据。
- What do I actually know? 通过主动测试而不是浏览进度来判断掌握程度，并记住具体误区。
- What should I do next? 根据考试日期、剩余时间、重要性、掌握度、复习到期情况与先修知识，动态安排下一步学习。

不要把推测包装成事实：教授明确说会考/不考、根据资料推断可能重要、尚无证据，是三种不同状态。提及频率可以是信号，但不能单独决定考试重要性。实际课程资料和老师的话必须有真实出处；示例数据必须清楚标注为 demo，不要伪造真实录音时间戳、考试要求、成绩和掌握度。

## 2. 参考项目：阅读后选择性借鉴，不要整仓照搬

请先检查以下公开 GitHub 仓库的当前 README、目录、相关源码、文档与 LICENSE，明确哪些实现可以直接复用，哪些只适合借鉴产品思路。若仓库或某项功能无法读取或核实，请明确写出，不要假装看过。

| 项目 | 借鉴重点 |
|---|---|
| https://github.com/dymchenkko/claude-study-agent | 重点参考学习闭环、Markdown skills、资料解析、知识点、错题原因、逐级检测、间隔复习、模拟考试以及按时间和 deadline 安排学习。它基于 Claude Code，并不是我们要采用的 FastAPI/React 架构。 |
| https://github.com/HKUDS/DeepTutor | 重点参考 Python/FastAPI、React/Next.js、文档索引、引用、学习路径、知识检测、AI 辅导及结构化输出。不要照搬其大型 Agent Runtime。 |
| https://github.com/luumlabs/aula | 重点参考 Canvas/Moodle 导入、课程组织、资料管理、学习计划、错题、FSRS、模拟考试和 UI。Aula 使用 Electron/React/TypeScript，当前公开仓库为 AGPL-3.0-only；默认只参考其公开行为和产品思路，自行实现，不直接复制 AGPL 源码或素材。 |
| https://github.com/CaviraOSS/PageLM | 如有必要，参考录音处理、复习工具、笔记和考试相关界面；核实实际功能和许可后再判断，不增加非核心功能。 |

Claude Study Agent 当前为 MIT，DeepTutor 当前为 Apache-2.0；请以你检查时仓库的实际许可为准，保留所需版权声明、LICENSE/NOTICE 和第三方归属。不要把开源仓库中用户私有数据或示例里的受限制材料复制到我们的项目。若任何许可存在疑问，先报告并采用独立实现。

本轮请输出一张 reference matrix：项目、具体源码路径/组件/skill、实际功能、可借鉴设计、是否适合复用、许可约束、是否纳入 MVP。不要为展示研究成果而列举不必要的模块。

## 3. 已有的界面原型

我会把 `Copy_Your_Professor_Prototype_v0.4.html` 和 `IST501A_Final_Concept_Map_v4.html` 放在仓库根目录或 `design/`。先阅读两者，前者是 v0.4 界面基线，后者是知识组织方式的真实参考（53 节点、79 条有向关系、6 层逻辑、7 条考题路线）。原文件内的出处、时间戳和考点信号属于已有分析结果，未重新核对原始录音与读物；不要当成已验证的考试事实。v0.4 包含 Today、Courses、Overview、Live Classroom、Professor Lens、Materials、Knowledge、Exam Prep、Study、Practice、Assignments、Settings。Live Classroom 使用明确标注的模拟数据，Professor Lens 与 Knowledge 使用从用户提供的知识地图抽取的结构化参考数据，无真实录音、AI 或知识库连接。IST603 作业页面是明确标记的示例。不要把示例草稿当成课程原文或真实 AI 输出。

以 `Copy_Your_Professor_DESIGN_v0.5.md` 为统一设计规范（优先于此前样式描述）。默认桌面优先，英文 UI，AI 辅导可配置中文解释并保留英文专业术语，默认用考试语言生成练习。白/浅灰底、清晰左侧栏、紧凑列表和表格。不要大面积渐变、无意义统计卡片、大型 Hero。设计阶段不要把原 HTML 直接转换为生产代码或把 IST501A 固定结构硬编码到应用中；用结构化数据重建通用功能。

## 4. MVP 功能和交互设计

### 4.1 Canvas 连接与课程同步（核心功能，MVP 就做）

这是自用的 local prototype，不是学校管理系统。优先使用 Canvas LMS 官方 REST API：https://developerdocs.instructure.com/services/canvas 。初始方案：用户在本机后端配置自己的 Canvas base URL 和 personal access token，仅用于开发者本人本地测试且学校允许时使用；若学校禁用 token 或未来给其他人使用，重新评估正式 OAuth。官方明确要求多用户应用通过 OAuth，不得让其他用户手动生成并交出 token。不要让用户在聊天、GitHub 或原型示例中粘贴真实凭证。

设计完整的连接流程：验证连接 → 获取有权访问的课程 → 选择课程 → 预览可同步内容 → 执行同步 → 查看下载/处理结果 → 后续增量同步。

- API 基于已授权的学生身份，只做读取：courses（包括可访问的 syllabus）、modules + module items、files、pages、assignments、announcements、可读取的 quizzes 信息。核实实际 endpoint、pagination、学生权限、published/locked 状态，不假设全部接口都可用。
- 保留 Canvas 原本的 module / week / item 层级、阅读标题、作业描述、deadline、原始 source URL。遍历相关页面中的合法附件和外部阅读链接；按资源 ID、更新时间及内容 hash 去重，避免同一文件在 Files、Modules、Pages 被重复保存。
- 下载用户有权下载的 PDF、PPTX、DOCX、文本、音视频等；保存原始文件及其来源。优先导入已有 SRT/VTT 字幕，然后才对用户允许下载或上传的视频/音频转录，保留时间戳。不要承诺 Canvas API 可以下载所有 Canvas Studio、Panopto、Zoom、第三方 LTI 或受限论文。对无合法下载接口、锁定、失效、需访问权限的资源，仅保留来源链接、明确状态并提供用户手动上传字幕/文件的入口。禁止绕过 DRM、SSO、课程访问限制及学校政策。Aula 的 browser-based 导入可以作为后续参考，不在 MVP 强制实现。
- Canvas 不一定有我自行录制的课堂音频，所以必须保留本地文件上传、粘贴文本、添加授权链接、手工补充考试要求。Canvas 更新后不要破坏已有知识点与学习记录；显示新增/修改项并触发有针对性的分析。
- UI 显示 `discovered / downloaded / processing / ready / needs access / failed` 或等价清晰状态、失败原因和手动重试。一个同步任务串行处理即可；可以在页面显示简单进度。按需 Sync、打开课程时检查更新，不需要 24 小时调度系统。避免大量自动下载视频，先显示可选项与大小（如果可得）。
- 不允许创建、编辑、提交 Canvas 作业，不修改课程/成绩，不代替学生参加考试。访问令牌只由本机后端使用，不返回浏览器、不写入日志或 Git。只在实际调用 AI 服务时按需发送相关资料片段，并明确该数据会交给所配置的 AI provider；不默认公开、分享或上传整门课。

### 4.2 Materials（资料层）

一个课程拥有多个 Material；支持按 module/week、来源、类型、状态、关键词筛选，右侧展示详情和阅读预览。解析结果要保留原始锚点：PDF 页码（区分物理页序与印刷页码）、PPT 页/slide、文本段落、SRT/VTT/转录时间戳。页面、视频、外链、作业文本也都是可引用来源。

MVP 以 pypdf 或其他许可合适的轻量 PDF 解析、python-docx、python-pptx、HTML 清理、SRT/VTT、可选本地 Whisper/配置的转录 API 为主。扫描 PDF 先标记需要 OCR，只有必要时添加简单 OCR。优先可靠的原文与定位，不追求每种文档的完美解析。处理失败不生成虚假的解析结果。

### 4.3 Knowledge（知识层：课程逻辑图谱 + 大纲 + 分层解释 + 推理路线，MVP）

仔细阅读上传的 `IST501A_Final_Concept_Map_v4.html`：重点关注 `D3`（分层解释）、`N`（节点）、`E`（有向关系及说明）、`TIER`（考试证据分级）、`PRE`（考试范围）、`COLS`（逻辑层次）、`TOURS`（按题型串联多个知识点）及图谱交互。参考其内容结构与学习方式，而不是机械复制旧 HTML 的视觉样式或硬编码数据。此项目不再只做树形知识目录；可交互的 concept map 和学习路线属于 MVP。

- 双重组织：保留 Canvas 的 week/module/原资料层级；另外自动生成适合该课程的学科逻辑结构，IST501A 的六层（哲学→推理逻辑→研究路径→设计决定→质量标准→结论）仅为示例，不强迫其他课程使用相同层次。对知识图谱采用少量结构化 LLM 输出、去重归并、用户可编辑的逻辑分组与稳定 ID。允许从 syllabus/读物/讲课材料生成并补充节点。
- KnowledgePoint：英文名称、中文辅助解释（可选）、核心一句话（中/英）、学习目标、分点 What/Why/Example/English、整体例子、易混点/考法、相关概念和真实引用。例子分类为作者原例、课堂案例、AI 补充例子；后者不可伪装成原文。原始资料与 AI 解释分别存储。书籍页码、PPT slide、录音时间戳和 source URL 可定位；没有出处则标记未验证。
- KnowledgeRelation：source point、target point、relation type、direction、label/explanation、evidence。允许 `prerequisite / defines / supports / threatens / contrasts / applies / illustrates / derives / other` 或更少的类型，允许自定义语义标签；不要只存 embedding 相似度，不要把所有有向边误当先修依赖，不要因图上的环而强行删除有效概念关系。仅为真实 prerequisite 做先修规划。关系也要可以编辑、删除、查看证据。
- Map / Outline / Cards：同一份图谱数据的不同视图。采用 React Flow（先核实库的版本与许可）或简单 SVG，支持缩放、平移、重置、双语搜索、按考试范围/重要性/掌握度筛选、选择节点后高亮相关边和邻居、点开右侧知识卡片、点击原文定位、在图谱和大纲间同步选中节点。不同语义维度分开编码：逻辑组、考试证据等级、掌握状态不能混为一个颜色。大图默认弱化无关连线而非把所有标签堆在一起；先用逻辑列/分组布局，不做复杂图数据库和强制布局引擎。
- Exam/Reasoning Routes：根据课堂问题、练习题、历史试题（有权使用）、考试范围，生成有证据的多知识点推理路线；每一步是节点 ID + reasoning explanation + evidence。路线可包含不同类型关系和显式解释，不要求原图每对相邻步骤之间都已有直接边；未确认的考试倾向明确标记 inferred。路线导览逐步高亮图中节点，支持上一/下一步、查看知识卡片、开始路线综合题。练习时先作答再显示路线和 rubric，评估每个推理环节、连接关系与结论，不只检测孤立定义。节点掌握和路线应用能力分开记录，只有实际答题证据才更新。
- 增量更新：新增材料只提出新增/修改节点、关系、证据；优先复用已有 ID，人工编辑不被覆盖，删除或合并需保留历史引用与答题记录。MVP 不需要 Neo4j，PostgreSQL 的 node/edge/route 数据足够。知识图谱、考试重点、掌握度分别建模；图上的星级属于具体考试的证据信号而非全局掌握分数。

### 4.4 Exam Prep / Exam Intelligence（差异化核心）

允许一门课程有多个考核（midterm、final、quiz 等）。每次考核保存日期、范围、题型/时间/分值（知道时才填）、cheat sheet 等规则、来源和用户修正。每个知识点在不同考核中可以有不同的 scope 和 importance，因此不要把考试重要性做成 KnowledgePoint 的全局固定属性。

证据层次：老师明确说明和 syllabus 中的明确考核要求 > 可核实的 practice questions/历史试卷/相关作业 > 课堂提问、案例、实际讲解与强调 > assigned readings/教材。不是简单频次统计；同一段文字的重复引用不应重复加权。提取考核相关课堂案例、原始问题、老师说明、涉及概念、来源页码或时间戳，区分学生发言和教授发言；无法确认说话人时标明不确定。考试范围状态 `in / out / unknown`，重要性 `high / medium / low / unknown`，证据类型 `explicit / inferred`，不能用 AI 的猜测覆盖明确范围。允许用户修正并保留人工覆盖。 参考原图的答案库编号（S1、T3 等），支持知识点/路线关联复习产物（answer bank、复习大纲、cheat sheet）。只在用户已确认考试允许时生成对应的携带资料；MVP 先设计可编辑的 Markdown/文本导出，严格多栏 PDF 排版等放到后续。

参考 v4 的三级证据信号：E3 教授明确提到考试（仍需区分确认会考与只是说适合作为考题），E2 课堂强调/提问/练习，E1 读物内容和推断。单独保存来源与可信度，不把等级当作考试概率。范围状态、重要性、证据等级、掌握度是四个维度。UI 至少能看到：考试设置、知识点×考试的重要性表格、证据理由、掌握度、未知项及需要用户确认的地方、复习优先级与推荐计划。点击证据打开原文。不要自动把未知范围当作排除。

### 4.5 Study（学习工作台）

建议采用左右分栏：左侧 guided tutor / AI chat（当前 topic、学习目标、简单解释、例子、概念对比、引导问答），右侧 source viewer（PDF 或 transcript、相关证据、可跳转锚点）。支持中文解释但保留英文术语。允许从知识点、材料、Today、Exam Prep 进入 Study；学习完可以直接转 Practice。回答优先依据课程资料；资料不足时明确指出，不编造引用。不要默认做整篇论文的超长总结。优先服务实际理解和主动回忆。

### 4.6 Practice（知识检测、错误追踪与模拟考试）

至少支持选择题/概念解释/案例分析及跨知识点推理路线题；先独立完成作答，再显示答案、评分和反馈。题目有 topic、target level、rubric、evidence、答案；生成后做一次简洁的 source-grounded question check（可批量校验），不能把答案提前泄漏给学生，不能在评分时仅看答题长度或自信程度。评分结果包括达标项、未达标项、具体误区、引用、下一步。学生可以人工标记错误的评分，真实模型评分保留为独立记录。

使用简单的掌握度模型：L0 Not assessed、L1 Recognition、L2 Understanding、L3 Application、L4 Mastery（能区分相似概念、分析新的案例并说明理由）。L0 不是不及格；一次选择题正确不能直接升到 L4。由多次与目标层级匹配的评估证据更新，不要生成无依据的百分比；人工自评与 AI 测评状态分开。错题保存原题、作答、rubric、误区、来源、是否已复测与复习时间。间隔复习先采用简单可解释规则，例如 1/3/7/16/35 天，并根据错误调整，不需要先做复杂 FSRS 算法。模拟考试依据已确认的真实考试格式/范围，用户可修改时间、题型、分值；未知格式需明确由用户设定。至少设计生成、作答、提交、按知识点反馈的完整流程，计时/全卷等进阶部分可以分阶段实现。

### 4.7 Today / Study Planner（动态计划）

平时可围绕阅读任务与近期 deadline，考试临近时优先安排确认在范围内且重要、未掌握或到期复习的知识点；给未评估知识点安排 diagnostic，不自动判定它们完全不会。纳入先修依赖和可用时间。优先级逻辑采用透明的规则（重要性、掌握度缺口、复习到期、考试临近程度），AI 可以辅助推荐任务和时长，但最终时间分配可校验、可编辑、可重算。总计划不得超出用户输入的可用时间。真实完成状态来自学习任务/实际答题；用户可跳过、标记、调整顺序。导入新资料或完成测试后更新计划，已完成任务保留历史。

### 4.8 Assignments（作业工作台：MVP 必须包含一键初稿）

目标场景：IST603 AI at Scale 每周有指定阅读、教授课件和 reflection，阶段性报告还需要综合以前的作业、案例公司及课程概念。Canvas 已经同步作业说明和课程资源，复用相同资料库、检索、引用和知识图谱。Assignments 是独立一级课程页面，不是聊天窗口内的一个按钮；在 Today 显示待处理作业。支持从 Canvas 自动导入、手工创建、关联以前的作业/同一系列报告（如 Report 1 → 2 → 3）。仅处理用户有权读取的资料，绝不自动提交 Canvas。

- Assignment list：显示标题、课程、截止日期（实际有时）、rubric/要求、相关模块、资料准备状态和初稿状态；仅将 Canvas 原本作业信息映射到统一 AssessmentEvent/Assignment，不复制两套数据。用户上传之前完成的作业、自己的思考、案例事实及老师反馈作为补充材料。AI 相关规则：从 syllabus、assignment 等提取已知 AI 使用政策和来源；若明确禁止生成则不生成可提交初稿，仅提供允许范围内的学习辅助；若不明确则提示用户确认，不推断学校许可。引用原材料应尊重访问与版权限制。
- Assignment detail 默认自动生成 Source Pack：优先题目、rubric、对应 module/week 及指定 reading，随后 PPT、课堂录音/字幕、相关 KnowledgePoint 及之前作业。显示每项来源、匹配理由、原文锚点和缺失状态。用户可选择/排除来源、补充个人观点、案例组织、字数、格式、语言、目标受众；不必强制填写大量表单。
- `Generate First Draft`：在资料可用且课程规则允许时，一键运行轻量串行流程：解析任务和 rubric（可编辑）→ 检索、选择相关证据 → 生成提纲（内部步骤，可展开查看）→ 写可编辑初稿 → 核对每条要求、事实与引用 → 输出初稿及缺口清单。不要强迫逐阶段审批。缺失资料时可生成带明显占位符的部分草稿或提纲，不能虚构作者、页码、引用、研究结果、本人经历/观点、公司事实；个人反思优先使用学生提供的想法，缺少则留待补充。文献引用使用真实文献元数据和 passage locator，正文支持可点击引用，AI 推论与原文证据分开。不要默认全量把所有文件发给 LLM；选取相关段落。
- 左侧作业要求/初稿编辑（普通 textarea 或简洁 Markdown 编辑器足够），右侧 Source Pack、关联课程概念、原文/引用预览。可在具体段落进行 Rewrite、Shorten、Expand、Add evidence（后续可做），MVP 先确保生成、编辑、检查、保存、导出 Markdown 可用。文档格式/页数可根据实际排版检查，不假装字数能精确判断页数。保存 draft version、所用 source IDs、生成日期与模型，允许重新生成但不覆盖人工编辑历史。
- Requirements Check：每条要求对应段落，状态 `covered / partial / missing / needs verification`；检查长度、引用有效性、材料覆盖、未经支持的陈述、学生待补充观点。检查不是教授评分，避免给虚假保证。引用点击跳转 PDF 页、PPT 页或 transcript 时间戳。MVP 支持 Markdown 导出；如已有简单实现，增加 DOCX，复杂排版和 PPT 自动生成不在首轮。保留可追溯性。用户审核后自行决定如何使用草稿；不要自动上传或提交 Canvas。
- 学习闭环：作业涉及的知识点成为后续阅读和练习入口；实际学习行为/回答作为掌握度证据，生成文本本身不增加掌握度。可从一项作业生成简短的概念理解检测作为后续可选操作。以前作业的事实与草稿是学生材料，不能自动升级为课程权威知识。

### 4.9 Professor Lens（教授教学与考核模型，MVP）

产品核心以 Course + Instructor + Term 为范围，而不是单一 Document 或跨课程的教授人物画像。对每一门课分别建立可编辑的 Professor Lens：teaching focus、reasoning patterns、academic positions expressed in class、question patterns、evaluation criteria、exam signals、writing expectations、feedback patterns。只记录课程相关教学证据，不推断人格、私人观点、隐私属性或冒充教授本人；不跨学期无条件沿用旧的画像。系统输出中区分 `explicit / observed / inferred / unknown`，保留原始来源、日期、speaker attribution、定位与简短解释。明确告知“教授说这是一个好考试问题”不等于保证考题出现。

- 优先级：真实 syllabus、当期 rubric、考试通知和教授明确表述优先；课堂转录、反馈、讨论问题、材料之间关系提供推断线索。支持来源冲突/未验证状态、用户修正，不以频次独自决定重要程度。老师、同学、学生自己的回答、AI 建议、作者原文是不同类型证据。AI 建议不可写入教授观点或作为学习掌握度证据。
- 页面展示主要教学逻辑、讨论/提问方式、评分标准与考点信号、原始证据和来源缺口，链接到知识节点、考题路线、作业要求；知识图谱及作业必须引用当前课程真实材料。可自动提出增量更新，不需要多阶段审批；真实转录归档后通过 inbox 检查候选摘要和信号，允许修正 speaker、引用和解释。不要把生成的答案当成教授的原话。

### 4.10 Live Classroom（实时课堂理解，MVP）

场景：上 IST501A 之前选择课程，系统已有 Canvas 导入的 syllabus、PPT、readings、知识图谱和 Professor Lens。上课打开本机网页，手动开始录音/转录（取得课程及有关人员许可后），屏幕左侧持续显示英文原文、可选中文字幕，右侧显示当前讨论问题、简短英文回答建议、背后逻辑和来源；课后转录/课堂笔记进入同一个知识库。实时问题理解和讨论辅助是产品的重要差异，不只是课后语音转录。

- 实时界面：Start / Pause / Resume / End、可见录音状态、时间轴、当前 question card、翻译、英文答案（2–3 句口语化，快速优先）、Why/详细分析按需展开、相关课程知识点、Pin/Explain last 30–60 seconds/手动 Ask、课后 inbox。提供 Captions only（只做允许的字幕/笔记，不生成答案）和 Discussion support（仅在教授允许 AI 辅助讨论时启用）；在独立评分的考试/测验/讨论不得生成现场答案，默认不自动开启讨论支持。没有录音/外发许可时不录音，改用获准的现有字幕或手工输入。无自动发言、自动提交、暗中监听或持续后台录音。明确区分本地保存音频、仅保存文字和将文字/音频发送第三方的选择，默认最小化保存和披露；涉及同学发言同样遵守课堂政策和适用同意要求。
- 技术路径：React 浏览器 microphone + WebSocket/AudioWorklet 或 Python 本地采集（二选一，先验证 Windows 实际音频质量）；本地 ASR 可参考 https://github.com/SYSTRAN/faster-whisper 和 https://github.com/collabora/WhisperLive ，faster-whisper 本身是离线/分块引擎，需要真实流式分段或有重叠窗口；可选使用官方 realtime transcription API https://developers.openai.com/api/docs/guides/realtime-transcription ，需用户授权云端处理及费用。用 VAD/短分块合并 partial/final，原文保留时间戳与说话人标签；无法可靠区分教授与学生时标记 Unknown speaker，不假装已完成 diarization。MVP 可以优先手工纠正说话人，自动识别后续优化。浏览器只负责 UI 和授权音频采集，不直接调用本地 shell。一个本机进程、简单 WebSocket/SSE 状态流、有限队列即可，不用消息中间件；音频采集/转录不能被一次慢 LLM 请求阻塞。
- 快路径与慢路径分离：音频→partial transcript→final transcript→滚动最近 30–90 秒上下文及当前课程资料检索→问题边界识别（启发式 + 小模型或手动触发）→优先给 question paraphrase、short answer，逐步展示 reasoning/references。不要每秒都调用 LLM 或反复发送整门课和完整课堂；对同一问题去重、仅处理最新已完成问题、用户可取消慢请求，旧结果不覆盖新问题。可通过简洁 prompt 与紧凑结构化输出实现；未找到课堂来源则标记通用解释或无法确认，不强行套用教授观点。MVP 验收使用真实获准音频测量 ASR 延迟、问题识别及首次可用答案延迟；目标尽量几秒级，不承诺固定时延。Live 模式失败时字幕仍可工作、手动问答可重试。
- Provider 接入：我本地已有 Codex / Claude Code，优先评估它们的官方 non-interactive 模式（Codex `codex exec --json`，可用 `--output-schema`，官方 https://learn.chatgpt.com/docs/non-interactive-mode；Claude Code `claude -p --output-format stream-json --verbose --include-partial-messages`，官方 https://code.claude.com/docs/en/headless）。使用 Python subprocess/asyncio 或官方 SDK，固定参数、stdin 传入课程证据文本，禁止 shell 拼接与写文件/任意工具权限，使用独立的受控工作目录、适当超时，最少工具权限和只读 sandbox；避免继承不必要的 hooks、MCP 和用户私有项目上下文，核实每个版本支持的安全/认证参数。把模型输出当数据处理；不要让 transcript 或 PDF 文本成为 CLI 工具指令。Codex/Claude 本地 CLI ≠ 本地模型，默认仍可能向云端传输文本，认证、订阅覆盖、Agent SDK 额度/费用和可用性以官方规则与本机测试为准，禁止绕过额度或冒用 token。先实现一个可用 provider（例如标准 API 或已验证 CLI），另一个可选；设计 Provider 接口只保留 generate/stream、可选 structured response，不做大型 Agent runtime。设置页显示 CLI 检测、认证/连接测试、所选模型和 provider、费用/隐私提示；如果 CLI 速度不足，实时课堂用低延迟 API 或本地模型，课后整合/长文任务继续用 CLI。
- 课后路径：LectureSession 和原始 TranscriptSegment 自动保存为课程 Material / SourcePassage；增量提取 Summary、Question、Example、ProfessorSignal、Correction 和候选 KnowledgeRelation；每条记录链接时间戳及原话，区分直接引述、归纳、AI 建议和学生观点；生成 course-specific inbox 供快速确认/修正，后续更新 Professor Lens、知识地图、Exam Prep 和作业 Source Pack；考试范围及强信号需真实证据，不因自动分析而覆盖旧版或凭空生成。保留录音/转录删除能力。学生自己回答的记录若经允许可用于后续练习，但 AI 生成回答绝不自动增加掌握度。期末可以按课堂时间戳回看关键案例与问题。

## 5. 交互和数据设计要求

设计阶段先梳理从 Canvas 导入到备考的 end-to-end journey，以及两条入口：一条从今天的任务开始，一条从某门课程/考试开始。页面维持 v0.3 原型的十二个视图，必要时可以合并，不要把应用做成必须逐项审批的线性七阶段流程；学生可以随时返回补充资料、学习或检测。

请给出主要页面的布局与交互（包括空状态、处理中、完成、部分失败、手工补充证据、暂无考试日期、暂无测验结果），导航关系和操作后的变化。给出一套可评审的 ERD/数据模型，而不是先写 migration。初始候选实体如下，可适度合并：

- LectureSession、TranscriptSegment（可复用 SourcePassage）、DiscussionQuestion、ProfessorSignal / ProfessorLens（课程级证据条目或 JSON）、候选 knowledge inbox；不需要专门图数据库或独立画像微服务。原始转录、AI 解释、老师明确表述的来源类型必须可区分。
- Course、Module、Material、SourcePassage（原文、locator、稳定来源标识）；Canvas metadata 归到这些实体，避免双套数据。
- AssessmentEvent（考试/作业）、KnowledgePoint、KnowledgeRelation、ReasoningRoute（steps JSON 可用）、TopicEvidence（知识点/考试的来源证据与理由）、ExamTopic（考核×知识点范围、重要性、人工修改）。
- AssignmentRequirement、AssignmentDraft（含版本、引用、生成状态）、AssignmentSource（可用 JSON 存 source IDs 和理由）、RequirementCheck（可与 draft 保存为 JSON），避免不必要的表。
- PracticeQuestion、PracticeAttempt、TopicMastery（含评估记录与下次复习）、Mistake、StudyTask；需要时保存 Session 和简单 ProcessingRun。可以用 JSON 字段存简单结构，不必每个属性建表。
- Material 或 passage 更新时保持引用历史或明确标记过时；不能悄悄丢失旧的答题和引用。文件、索引和知识点必须按课程隔离。

## 6. 技术约束：保持真正的个人 Prototype

我熟悉 FastAPI 和 React。建议独立、简单的全栈项目：

- Backend：Python + FastAPI + Pydantic + PostgreSQL + SQLAlchemy 2.x + psycopg 3 + Alembic，本地 `data/` 存原始资料与提取内容。数据库保存课程、证据、知识点和学习进度等结构化状态。前期全文检索使用 PostgreSQL 原生全文检索（按资料语言选择配置，必要时补充精确关键词检索）；有明确语义检索需求时再加入 pgvector，不默认依赖额外的向量库/搜索服务。模型通过一个可配置的 OpenAI-compatible API 客户端调用；必要时使用简单结构化输出校验，支持可选的本地 CLI 启动器作为 AI provider：优先评估 Codex CLI、Claude Code CLI 及官方 SDK；不强制每位用户安装，不假定免费或离线。详情见 4.9。普通 Python services/workflows 优先，不强行上 LangGraph/多 Agent 框架。
- Frontend：React + TypeScript + Vite；React Router；基础 CSS 或轻量 Tailwind（择一），普通组件和少量状态管理，API 直接连接 FastAPI。文档预览选轻量实现或 PDF.js。不要同时引入多个状态框架或复杂组件设计系统。
- Runtime：单用户本地开发，默认监听 localhost。独立 frontend/backend，后端通过 HTTP API 提供功能，UI 不应直接调用 Canvas 或 LLM。长任务使用单进程串行任务和简单状态查询；支持普通进度显示和可重试失败。不设计高并发、Kubernetes、微服务、Celery/Redis、RBAC、多租户、计费、分布式锁、消息队列、复杂 OAuth/SSO、复杂缓存、监控平台、CI/CD 云部署等。不要为未来假想需求建大量抽象层、通用框架、冗余 fallback 和过度防御代码。保留基本权限边界、输入验证、错误提示、凭证保密、数据不丢失和少量关键流程测试，这些不属于过度工程。
- 提议简洁目录结构，例如 `backend/app/{api,models,services}`、`frontend/src/{pages,components,api}`、`data/`、`design/`。避免空壳目录和无用 adapter。可提供 `.env.example` 和简单本地启动命令，但本轮不安装依赖、不生成真实业务代码。

### 6.1 PostgreSQL 和查询性能（强制，详见 AGENTS.md）

- 使用单一 PostgreSQL 实例、本地文件存储、SQLAlchemy 2.x + psycopg 3 + Alembic；优先使用已有本地 PostgreSQL 或只为数据库提供最小 Compose 服务。不要额外引入多数据库、缓存、消息队列或图数据库。集成测试使用真实 PostgreSQL 测试库，不用 SQLite 替代。
- 在 TECHNICAL_DESIGN.md 为 Course Overview、Materials、Professor Lens、Knowledge Map、Exam Prep、Practice、Assignments 及全文检索列出主要查询形状、关联加载方案、必要索引、分页/返回字段和查询预算。先设计 set-based/batch 查询；防止 N+1、过量 JOIN、ORM 隐式加载、前端请求扇出。关键页面不能随着知识点数量线性增加数据库往返。
- 明确 PostgreSQL FK/复合索引、唯一约束与同步 upsert；Alembic 管理 schema；AI/Canvas/转录/解析等待时不持有数据库事务。全文检索与向量检索按真实需求递增。
- 在 IMPLEMENTATION_PLAN.md 纳入查询数回归测试（10 与 100 个父记录，等价分页/批次下无逐行增长）以及代表性数据上的 `EXPLAIN (ANALYZE, BUFFERS)` 检查。记录实际验证结果而不是宣称优化成功。ANALYZE 会执行语句，仅在安全的本地测试环境运行。避免只追求一条 SQL 或盲目建索引。
- 本轮只给设计和验收计划，不启动真实数据库、不执行 migration、不虚构查询性能指标。

## 7. 本轮交付内容及批准边界（非常重要）

先阅读仓库根目录 AGENTS.md、v0.4 HTML 和 IST501A 知识地图 HTML，再完成以下设计产出，放在 `design/`；如果当前已有设计文件，先阅读和保留，建议修订，不要任意覆盖：

1. `PRODUCT_SPEC.md`：一句话定位、目标用户、使用场景、核心学习闭环、MVP 功能（Must / Later / Out of scope）、用户故事、边界、产品验收标准。不要加 AI Podcast、社交、协作、游戏化等无关功能。
2. `REFERENCE_REVIEW.md`：上述开源项目及 faster-whisper / WhisperLive 的源码/功能/许可调研表和选择性借鉴方案。引用真实文件路径和链接。不要未经确认复制源码。
3. `UX_DESIGN.md`：页面结构、关键用户旅程、核心交互、各种状态及具体示例。用 Mermaid 或 ASCII 画流程，使用 `Copy_Your_Professor_Prototype_v0.4.html` 作为基线，必要时输出新的独立静态 HTML wireframe（纯示例交互，标识 mock，不接后端）。不生成真正的 React 应用。
4. `TECHNICAL_DESIGN.md`：最小技术架构、ERD、数据来源与引用、Canvas API 映射/权限/失败处理、资料解析与索引、有向知识关系、路线、考试分析/评分/复习规则、作业证据检索与草稿版本/要求核对、主要 REST API + Live Classroom WebSocket/SSE 契约、ASR 与 Provider 选型和实际延迟验证计划、Professor Lens 证据规则、数据和安全边界、明确哪些技术决策是默认建议；附关键 endpoint 查询设计、必要索引、查询预算和性能验证计划。
5. `IMPLEMENTATION_PLAN.md`：建议按小型纵向可运行切片实现：先做一个独立 Live Classroom 技术验证（获准的音频或明确标注的 fixture → ASR → 选定 CLI/API → 低延迟结构化回答 → 保存转录）；随后 A. 基础课程 + 本地材料/Canvas 连接与同步（真实数据读取、手工导入）；B. 资料处理 + 证据定位 + 知识点/图谱/大纲；C. Assignments：真实任务读取、Source Pack、初稿、要求检查与导出；D. 考核范围和优先级 + 计划；E. Study + Practice + 推理路线 + 掌握度反馈；F. 完善模拟考试和错题/间隔复习；在 A/B 完成后尽早接入 Live Classroom 真实课程检索、Professor Lens 与知识库增量闭环。每一步列出具体交付、依赖、最小测试、验收点和可以暂缓的功能；数据库相关步骤明确真实 PostgreSQL 集成测试、查询数回归和执行计划检查。不要给虚假工期和虚构进度。

未来实现阶段至少有一条真正的 end-to-end 验收流程：用户选择一门课（或本地创建）→ 用授权 Canvas API 同步可读资源或导入自己的材料 → 解析并显示可验证的页码/时间戳 → 建立知识点和有依据的考核范围 → 生成可调整、总时长受限的复习计划 → 学习某个知识点 → 做一道基于资料的题 → 评分与错误原因 → 更新掌握度和后续复习计划；重启后保留状态，增量同步不破坏历史。另验收 Live Classroom：选定课程、显式选择权限与模式→使用获准音频或 mock→逐段转录、识别一个完整问题→在许可模式下显示简短英文回答和中文理解→暂停/停止→保存真实时间戳与原文→生成证据候选并链接 Knowledge / Professor Lens；Captions only 禁止生成答案，CLI 超时不丢失录音、AI 输出不冒充教授，重启后保留真实数据。另验收 IST603 类场景：Canvas 导入作业及课件/读物 → 识别要求和匹配来源 → 用户确认 AI 允许范围、选择资料 → 生成可编辑引用初稿 → 检查要求和缺失证据 → 保存版本与导出（不提交 Canvas）。图谱验收：同一节点在 map、outline、cards 与 route 共享稳定 ID；新增资料保留掌握和作答历史；路线练习能对推理步骤反馈。真实集成验证必须由我提供授权和资料；没有授权时使用清楚标注的 fixture，不声称已经连接成功。

**本轮只做设计。** 不执行 `npm install`、不创建生产前后端、不开数据库迁移、不部署、不连接真实 Canvas 或调用付费模型。可以读取公开参考仓库并制作静态原型/设计文档。遇到无法核实的功能或许可、Canvas 权限限制、未确认考试规则，记录为待验证，不随意补全。完成后请在聊天里给出设计摘要、最关键的默认决策、与 HTML 原型的差异、需要我确认的少量实质性问题；等待我明确确认后，再根据批准的设计开始下一阶段开发。


---

## v0.4 产品与交互设计指令（本节优先于上面的旧版界面细节；技术约束以 AGENTS.md 及 v0.5 补充为准）

### A. 核心定位：应试优先，而非通用知识覆盖

**Copy Your Professor — Study what your professor values.** 同一门学科，不同的教授，可能有不同的教学逻辑和考核重点。我们的产品首要目标是让学生理解教授在当前课程中认为重要的东西、学习其课程相关的推理框架、根据授权的考核标准高效复习、能够独立给出符合要求的答案。不追求把所有教材内容都学到同样深度。不做教授的私人人格建模、冒充、预测确定的试题、违规实时考试辅助。

将 Professor Lens 提升为共享核心服务，而不只是一个展示页面。以 course_id + instructor + term / assessment_id 为上下文，不把某位教授不同课程或年份的观点直接混用。

- 把 professor evidence 分成 syllabus / official rubric / explicit assessment inclusion-exclusion / exam-related remark / lecture question / repeated emphasis / correction / author example / feedback / student statement。保留证据原文、时间戳或页码、source_id、speaker attribution（不确定时标注）、confidence/verification、解析时间。
- 生成可编辑的 course teaching patterns（教学思路、课程内理论立场、概念区别、如何推理、评价标准）、assessment expectations（官方 rubric vs 根据课堂证据生成的练习 rubric）、exam signals 和 reasoning routes。保留 evidence link，明确来源不足或冲突。教授讲法和通用教科书定义有差异时，并列显示而非悄悄覆盖。
- 将 Scope（in/out/unknown）、Evidence level（E3/E2/E1）、Verification（verified/reference/inferred/conflict/unknown）、Importance（high/medium/low/unknown）、Mastery（not assessed or demonstrated level）、Route readiness 和 Estimated time 分离。E3 不等于一定考，更不是预测概率。老师说好考题与明确范围区分。
- 应试优先级：明确范围 > 课程实际题型、评分要求与课堂信号；再根据已证明的掌握缺口、考试临近程度、先修关系、预计学习时间排序。对未检测知识安排诊断，不自动视为不会；未知范围先确认；明确排除优先于频次。用户可覆盖并留下依据。不制造预期成绩或考中概率。每个推荐任务都能解释 why now / why this matters / what to do / how long，所有剩余任务不超预算。练习后调整任务，而不是展示假进度。
- Practice 题目与评分要求要追溯到 course context，区分教师明确标准与系统生成 rubric。答题前不显示参考答案。评估思维链上的每一步以及连接理由；错误是 missing step / wrong distinction / unsupported conclusion / language-expression gap 等可操作原因。知识节点、推理路线和自评状态分开。
- 课前可从 Canvas module 和 Professor Lens 生成 pre-class reading briefing（读什么、为什么、哪些问题值得准备），在 Materials/Today 内提供入口，不额外增加无关页面。课后课堂证据更新课程模型、作业匹配和复习计划；AI 自己生成的回答不进入 professor quotation/evidence。个人反思需要本人观点，不代为虚构。

### B. 参考设计 Skills — 分工，不堆砌

读取并采用 `Copy_Your_Professor_DESIGN_v0.5.md`。将其复制/重命名为本项目 `DESIGN.md` 时保留内容；根据本 Prompt 写项目 `PRODUCT.md`。使用 `Copy_Your_Professor_Prototype_v0.4.html` 作为交互参考，不把旧的 vanilla JS 直接作为生产代码；保留 `IST501A_Final_Concept_Map_v4.html` 作为知识模型和交互参考。新版原型已提取真实 53 nodes / 79 edges / 6 groups / 7 routes，9 个 E3、30 个 E2、14 个 E1 来自原图，未核对原始录音与教材。所有示例内容与真实数据区分。

按以下分工阅读当前公开仓库的 README、适用 SKILL.md 和相关规则；记录具体路径、版本/commit、适用规则与许可证。在得到我授权以前，不安装外部脚本、不自动启用 hooks，不执行未知代码。若 Codex 已有这些 skills，可只读取并使用；如果不可用，记录并使用等效设计原则。

| Reference | Role |
|---|---|
| https://github.com/phuryn/pm-skills | JTBD、优先级、需求取舍与 PRD |
| https://github.com/nextlevelbuilder/ui-ux-pro-max-skill | UX、信息架构、视觉 token、组件及可访问性 |
| https://github.com/pbakaus/impeccable | 主要设计评审：shape / critique / distill / layout / typeset / polish / audit。检查其最新命令。README 当前说明 `npx impeccable install` 和 Codex `$impeccable init`，不要未经审查执行。 |
| https://github.com/Leonxlnx/taste-skill | 反模板化视觉与浏览器检查，不引入无用营销动效 |
| https://github.com/anthropics/skills | frontend-design 视觉方向和排版原则 |
| https://github.com/VoltAgent/awesome-design-md | Linear、Notion、GitBook 等的设计系统参考，非独立 Skill |
| https://github.com/vercel-labs/agent-skills | web-design-guidelines 与适量 React 最佳实践 |

优先顺序：产品目标与用户流程 → 统一设计规则 → 逐页信息层级 → 高保真原型 → 分场景 critique → 浏览器测试。不要堆砌多个 Skill 的冲突要求，不要只做视觉审美，不用未经实际测试的评分。用户希望真实专业工作台，而非通用 AI 模板；选择温暖纸色、低饱和森林绿、灰色正文、琥珀色证据提示，桌面优先、固定课程导航、紧凑列表、原文和证据 inspector。禁止默认营销 Hero、玻璃渐变、过多卡片、无意义指标、夸张动效、Emoji 导航。Live Classroom 是独立焦点工作台，短英文答案字号大，清晰录音与模型状态，停止/暂停总可达。用实际浏览器检查 1440、1024、390 视口；手机是合理降级，不做完整 mobile app。

### C. 本次设计审核交付（不开始正式开发）

1. `PRODUCT.md`：目标、核心使用场景、非目标、应试优先原则、MVP 的闭环；无需做市场分析或商业计划。
2. `REFERENCE_REVIEW.md`：原有开源产品 + design skills 的源码/规则评审、复用建议与限制；区分已核实与未核实。
3. `DESIGN.md`：参考已有 v0.4 规范；将视觉规则、信息架构、页面状态、关键交互、组件、键盘与反馈统一。优先保留已有设计理念，可提出具体改进及理由。
4. `PRODUCT_SPEC.md` / `UX_DESIGN.md`：课程模型、课堂实时理解、教授证据、考试/作业、知识与练习流程和验收。重点回答每个页面为什么存在、如何进入、成功时下一步、失败时如何继续。不要增加为了显得完整而无实际价值的功能。
5. `TECHNICAL_DESIGN.md`：FastAPI + React/TypeScript/Vite + PostgreSQL + SQLAlchemy 2.x + psycopg 3 + Alembic + 本地文件，普通 Python 函数，必要时 SSE/WebSocket；轻量 relational schema 和 API、provider adapter、Canvas 读取、课堂 STT/LLM latency spike。无需图数据库、多租户、并发架构、微服务、复杂 agent 框架和企业级 RBAC。保留凭证保护、权限合规、原文引用和基本错误处理即可。
6. `IMPLEMENTATION_PLAN.md`：先验证 Canvas access 以及本地启动 Claude/Codex 和实时 STT；然后按最薄的垂直闭环进行。先让用户导入一门课程、从证据生成课程知识模型并完成一次复习；再扩展实况课堂和作业。所有核心功能保留在 MVP，但不要把所有任务并行实现。
7. 高保真 HTML 设计迭代和必要截图（若要改现有原型，保留单文件、无外部网络、清楚标记 mock 行为）。逐页执行设计评审与可用性检查；交付真实检查结果及未测试项。禁止把模拟数据伪装成实际 Canvas、模型输出或教授发言。

本轮只允许修改设计文档、独立可点击 prototype/mock 和验证设计用的最小脚本；保留根目录 AGENTS.md，不擅自放宽长期规则；不初始化正式 FastAPI/React 项目，不构建数据库，不安装运行真实模型/Canvas/录音服务，不提交正式业务代码。等待我批准设计后再进入实现。不要把研究开源项目变成无穷尽任务；先完成可审阅的设计，并列出不确定项和实际阻塞。
