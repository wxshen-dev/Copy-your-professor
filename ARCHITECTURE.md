# 项目架构与代码归属

## Materials 中的作业参考资料

- 作业检索优先覆盖相关资料。`services/references.py` 用作业标题和要求查找同课资料，保留直接附件，合并模型选出的至多 12 项和本地标题命中补充的至多 3 项，按内容去重。允许只根据标题推荐、跨周查找和标明后续复习材料。模型无需提供成对引文。服务核对资料与原文位置的归属，读取旧清单时继续核查访问权限和版本。独立评分表用于本地打包，不单独发送给模型。
- `reference_files.archive` 先读取当前作业和可选的历史推荐，结束事务后读取本地完整 HTML。直接链接的同课可用文件、页面和上游作业说明用一次批量查询解析，再结束事务后写 ZIP。只跟进一层。`services/reference_brief.py` 负责正文、独立评分表、正文评分段落和离线索引。索引转义原文，使用相对路径，无脚本，不加载远程资源。即使关闭模型也可导出基础包。已配置禁止 AI 的作业不会导出旧模型推荐。

- `core/config.py` 的 `reference_search_enabled` 统一决定检索按钮和服务权限。`CODEX_REFERENCES_ENABLED` 可以单独覆盖通用开关。`integrations/llm.py` 的 `codex_reference_json` 在临时工作目录检查 ChatGPT 登录，移除 API 密钥环境变量后使用官方 CLI。普通模型调用仍受通用开关约束。

- `MaterialInspector.tsx` 在原位置切换作业要求与 `References.tsx`，两者和附件卡片共用 `LocalOriginal.tsx` 的文件操作。`shared/api/references.ts` 负责请求、文件链接与下载。普通 Open PDF 打开整份文件，只有从明确的证据引用进入时才保留引用定位。
- `api/references.py` 提供课程资料下的 GET/POST references、GET references/archive 和 POST open-slides。读取清单、返回原文及导出均不运行模型。`contracts/references.py` 定义输入和返回结构。`services/references.py` 检查课程、作业权限、模型开关、ID、原文定位和版本，并合并附件、模型推荐、本地文字匹配与原文链接。
- `persistence/reference_queries.py` 按附件优先、正文相关度和稳定 ID 排序。每次至多发送 150 条同课 Canvas 候选，每条至多两段 340 字符摘录。本地标题检索覆盖候选中的所有 PDF，已入库的课堂摘录仅作本地文字匹配。释放数据库事务后，`integrations/reference_inference.py` 才通过现有官方 Codex CLI 集成请求一次结构化选择。
- Alembic `0033_reference_pack` 和 `persistence/models.py` 以作业资料 ID 保存一份可替换的 PostgreSQL 清单及版本哈希。原件仍由资料库管理。`services/reference_files.py` 复用 `learning_materials.original_file` 的路径检查，按需打包或响应显式的 Windows 演示文稿打开请求。历史手工来源独立保留。

本文件记录已经落地的目录结构与依赖方向。产品原则和阶段验收分别以 `AGENTS.md`、`IMPLEMENTATION_PLAN.md`、`FRONTEND_ACCEPTANCE.md` 为准。Phase 5–8 的独立功能在既有分层内增加考核、学习计划、Study、Practice、Materials 作业支持与模拟考试模块；数据库变更由 Alembic 0017–0025 管理。

## Canvas 正文引用与本地预览

- `services/canvas_import.py` 在写入前调用 `canvas_links.py`，只从同课可见来源跟进一层直接页面和讨论链接，按 Canvas 返回的规范页面地址去重。讨论只导入说明和附件。现有 `canvas_sync.py` 批量保存课程资料。模块、作业和引用主键的归属保持不变。
- `services/canvas_images.py` 定位原文嵌图并校验本地图片格式。`canvas_attachments.py` 复用只读下载逻辑，按本地课程与 Canvas 文件 ID 存放在忽略目录 `data/materials/<course>/inline/` 下。嵌图属于原 HTML，预览按现有段落位置引用。图片接口只提供本地栅格图，不接收任意路径或远程地址。
- `canvas_sync_issues.py` 解析已有同步记录，区分目录限制、原文链接不可用和同步故障。`canvas_catalog.py` 与 `canvas_import.py` 共享故障判断。`canvas_attachments.py` 在原有父资料查询中读取本课最近一次同步错误，按 HTML 锚点计算段内 Unicode 字符位置。`MaterialInspector` 只在预览里显示标注，不改动证据文本或定位。页头只显示数量与时间。`MaterialsPage` 与 Settings 仅在同步故障时提醒。`App.tsx` 通过 Courses 路由保存从资料页选课的返回意图。只有课程选择页负责手动切课。

## Materials 的课程分类

- `MaterialsMetrics` 只消费已有的目录计数、提交检查时间与课程同步摘要。`MaterialsPage` 管理同步反馈、跨视图筛选与弹窗入口。`MaterialFilters` 只保留当前草稿，选项来自目录响应。`PurposeDetails` 内的 `CategoryMenu` 按意图打开 `CategoryDialog`，审核和撤销沿用 `CategoryReview`，模型建议须单独确认。`MaterialInspector` 管理普通预览和引用返回，原件操作仍由文件组件处理。

- `contracts/categories.py` 定义七种用途和分类命令。0029 在课程分类上保存一级组，0030 允许直接选择一级并保留撤销所需的历史值。0031 将 Syllabus 加入选择、建议和历史约束。单条资料的一级选择和二级 ID 互斥。分类设为 Automatic 时，同一二级 ID 可出现在不同一级组下。目录和模型上下文共用 `persistence/library.py` 的来源及活动归组，不把浏览结果写入分类表。大纲附件按同课大纲的直接文件 ID 关联。待审按同课来源、版本和可审核条件匹配。
- `SourceInventory` 持有当前展开的一级组和窄屏目录返回位置。只在对应父按钮后渲染 `PurposeDetails`。子项直接使用目录响应中的 ID、名称和计数，展示文案由 `libraryLabels` 统一处理。展开导航和窄屏返回不需要获取新的分类数据。
- `persistence/library.py` 为每条来源解析有效一级用途 `family`，保留人工字段 `family_only`。同一筛选范围内至少两个有匹配项的已保存二级分类才展开。展开时，`detail` 的正整数表示已保存分类 ID，`auto:*` 表示按活动或来源归组的导航键。两类键由同一查询分区，组内分页沿用相同键。自动导航键不会写入分类表。`services/library.py` 负责显示名称和校验，失效选择回到整组首页。`purpose` 是跨视图的分类筛选，`review=pending` 只筛当前建议。

- 目录支持 By purpose、By module、Submissions、All materials。学习用途由本课目录及人工决策决定。普通资料按 Canvas 类型、文件格式、提交状态和截止日期筛选。提交视图按状态导航，筛选限于日期和提交方式。活动类型、明确提交要求、提交凭据和评分各自独立。活动提示不能写回学习用途。Submissions 的 `work_count` 统计本课已核对的全部活动，包含无需线上提交的活动。跨状态汇总单列，不能与状态相加。
- `persistence/library.py` 从同课 Canvas 文件引用关联附件与模块。优先保留直接模块位置，同一模块多个可读父项引用同一附件时只增加一个位置。派生位置不会修改 Canvas、材料或引用 ID。目录与待审使用同一来源版本以及人工审核条件，`persistence/categories.py` 保留更严格的模型输入限制。已可读的作业若关联受限讨论，可人工处理已有的标题建议，禁止把锁定内容带入推理。
- `App.tsx` 支持打开包含课程 ID 的 Materials 本地链接。`MaterialsPage` 管理当前课程视图，`MaterialFilters` 直接使用当前目录返回的选项，打开和关闭不触发分类目录请求。提交筛选只更新条件，切换到提交视图或离开时只保留共享的截止日期和搜索词。`SourceInventory` 在结果相同的单状态与线上汇总间去重。审核数随目录请求返回，无额外逐条调用。

- `api/categories.py` 声明 `/courses/{course_id}/categories` 下的目录、改名、归类、分析与审核接口。`contracts/categories.py` 校验命令和输出，API 不决定归属。
- `services/categories.py` 负责名称校验、手动选择、锁、审核及撤销。以课程行锁串行化短写入，批量决策先核实所有记录，任何一条过期就拒绝整批。撤销恢复此前的归属及锁状态，保留分类目录。
- `services/category_analysis.py` 获取同课快照、释放事务、按 32 项分批请求、重新校验版本和人工修改。全部成功后才写建议。`integrations/category_inference.py` 只构造提示和解析结构化响应，复用 `integrations/llm.py` 的官方 CLI。同步与普通读请求均无模型调用路径。
- Alembic 0028 与 `persistence/category_models.py` 分开存储分类定义、当前选择和建议历史。`persistence/library.py` 共享同一套去重资料和筛选条件，`persistence/categories.py` 管理版本、待审、摘要及批量写入。Canvas 使用本地稳定的资源 ID，本地导入使用材料 ID，均由课程 ID 限定。标题和内容摘要决定是否需要新建议。后端保留旧客户端的 `view=type`、`view=source` 兼容语义。前端将这两个旧链接及会话选择映射到 `all`，保留资料和引用定位。
- `MaterialsPage` 维护视图和筛选，`SourceInventory` 显示目录，`MaterialInspector` 提供标签入口。`CategoryDialog`、`CategoryReview` 和 `MaterialFilters` 分别处理编辑、审核和筛选草稿。分类和目录的请求分别属于 `shared/api/categories.ts` 和 `shared/api/learning.ts`，类型位于 `shared/api/types/`。

## 后端目录

| 目录 | 职责 | 例子 |
| --- | --- | --- |
| `backend/app/main.py` | 组装应用、注册路由、健康检查 | 不承载课程业务 |
| `backend/app/api/` | HTTP/WebSocket 路径、输入输出、依赖注入、协议错误翻译 | `courses.py`、`exam.py`、`study.py`、`practice.py`、`mock_exam.py` |
| `backend/app/services/` | 用例、课程规则、状态变更、事务、查询 | `exam.py`、`study_plans.py`、`study.py`、`practice.py`、`mock_exam.py` |
| `backend/app/contracts/` | Pydantic 请求/响应模型和跨模块类型 | `exam.py`、`study.py`、`practice.py`、`mock_exam.py` |
| `backend/app/persistence/` | SQLAlchemy ORM 映射、会话和复杂批量查询 | `models.py`、`database.py`、`graph_queries.py` |
| `backend/app/integrations/` | 外部或本机提供方适配 | Canvas 客户端、官方 CLI 文字模型、本机说话人特征 |
| `backend/app/core/` | 配置与通用业务错误 | `config.py`、`errors.py` |

依赖方向是 `api -> services -> persistence/integrations`。API 只处理协议和调用；服务不能导入 API，也不依赖 FastAPI。服务抛出 `UseCaseError`，API 统一映射成原有 HTTP 错误格式。WebSocket API 负责音频帧和事件协议；转写、匿名说话人估计、最终片段持久化在服务层。

ORM 模型就是持久化实体，不再复制一套一一对应的“实体层”。当前没有独立的记忆产品能力，因此不建空的 `memory/`。课程知识与来源证据保存在 PostgreSQL 中。

## 前端目录

| 目录 | 职责 |
| --- | --- |
| `frontend/src/entry.tsx`、`app/App.tsx` | 启动、导航、课程选择与路由 |
| `frontend/src/features/` | Today、Exam、Study、Practice、Courses、Settings、Materials、Knowledge、Lens、Candidates、Live 的页面和交互组件 |
| `frontend/src/shared/api/` | 单一 HTTP 客户端、按工作流拆分的端点及 `types/` 类型文件 |
| `frontend/src/shared/ui/` | 复用的视觉组件；持续按原型和截图完善设计系统 |

界面以 `DESIGN` 文档和本机 `ui-reference/` 为基准。`shared/api/index.ts` 提供聚合入口；实际端点由按工作流命名的模块维护。应用外壳负责选课和路由，课程页由 `shared/ui/PageHeading.tsx` 在标题上方显示一次课程标识。Practice 列表只读取答题摘要，选中一条历史后再取答案与 rubric。Study 按概念读取课程证据与至多 12 个关联概念；页面不逐卡请求。

## Phase 5–6 运行路径

- 考核范围与优先级：`api/exam.py → services/exam.py → ExamTopic/ExamTopicRevision`。预算计划：`api/exam.py → services/study_plans.py → StudyPlan/StudyPlanItem`；Today 汇总由 `services/learning_practice.py` 批量读取。
- Study：`api/study.py → services/study.py → KnowledgePoint、ProfessorSignal/EvidenceRecord、KnowledgeRelation`。前端 `StudyPage` 只编排概念与答题历史请求，课程解释与来源保留原字段；教授信号的核实状态由后端传递。
- Practice：`api/practice.py → services/practice.py → PracticeQuestion、PracticeAttempt、StudyTask`。服务检查路线题干、至少两步指引与每步来源，发布不可变的路线题快照；手工 recall/comparison/case 题校验课程概念与当前来源。提交答案后才返回 rubric，复查遗漏生成 Today 任务。前端 `QuestionAuthor` 只负责手工题表单，校验和来源定位由服务层拥有。自评不写掌握度。模型评分与 `topic_mastery` 尚未实现，见 `qa/phase-6.md`。

## Phase 7 作业入口

- 作业操作归属 Materials。应用外壳把旧书签 `/assignments` 重定向到 `/materials`。侧栏中 Live Classroom 归入 Course。
- 当前有 10 个主页面。选课和创建课程进入 Materials，旧 /overview 和 /assignments 地址重定向至资料页。Overview 专用查询、契约及端点已移除。课程列表由 `api/courses.py → services/courses.py` 在计数及分页前排除带双重测试标记的验证课。保留历史偏好记录和本地设置接口，Settings 只提供真实连接、导入同步和本机工具检查。
- 独立编辑、手工要求、段落选择、版本和 Markdown 导出接口已移除。历史关联表和 ORM 映射保留以保护数据并保持 Alembic 元数据一致。同步、评分表、个人提交记录、素材分类和参考清单继续使用各自的现有路径。

## Phase 8 独立运行路径

- `api/mock_exam.py → services/mock_exam.py → MockExamRun`。规则来源、明确纳入范围、题目所有步骤的有效课程来源由服务检查；创建时快照题目和 rubric，答题保存和提交改变 PostgreSQL 状态。接口在提交前屏蔽 rubric，提交后供学生自查；没有模型评分或掌握度写入。列表仅读取状态/数量投影，不加载答案正文和题目快照。
- `features/exam/ExamPrepPage → MockExamPanel → shared/api/mock_exam.ts`。考试页保留既有考核/学习计划布局，模拟考试是同页独立工作区。`MockExamPanel` 管理草稿输入、显式保存、重新打开与提交；切换 assessment 时按 ID 重新挂载。提交后的来源链接进入 Materials 对应材料与 passage。自动评分和错题复测仍属未完成 Phase 8 门槛，见 `qa/phase-8.md`。

## 已消除的耦合

- `main.py` 不再承载课程与设置路由。
- Graph、Lens、Candidates、Live 和 Canvas 不再从其他路由模块导入业务函数或请求类型。
- 资料解析和落盘在 `services/materials.py`；课堂最终转写在 `services/live_audio.py`。
- `MaterialsPage` 管理当前课程的目录查询、导入、同步和选中项。`SourceInventory` 统一展示用途、模块、提交活动和全部清单，`MaterialsMetrics` 汇总匹配数、总数及同步摘要，`MaterialInspector` 只读预览与引用定位。原 Canvas 模块面板和重复的前端请求已移除，后端 Canvas 资源与模块接口保留。
- `MaterialInspector` 将已保存文件交给 `LocalOriginal`，与 `CanvasFileCard` 共用 `OpenLocalOriginal`。PDF 支持真实页序引用，Office 和图片等原件以附件方式交给浏览器。`services/file_formats.py` 验证格式，`services/materials.py` 负责原件入库，保存状态 `saved` 不代表已解析。
- `CanvasClient.assignments` 按页请求当前用户的提交记录，在集成层丢弃答案、成绩和提交附件。`canvas_submissions.submission_snapshot` 分类，完整同步与 `POST /canvas/courses/{course_id}/submissions/refresh` 共用 `canvas_sync.sync_assessments`。快速核对只更新作业元数据，不覆盖本地写作、AI 使用政策、已保存页面或文件同步时间。
- `persistence/library.py` 按课程关联 assessment_event，负责过滤、分组、计数与分页。`SourceInventory` 复用资料目录与选择状态，`SubmissionDetails` 显示提交证据，`MaterialsMetrics` 集中显示核对时间。All online work 是汇总入口，不能与状态分组相加。
- 迁移 0027 增加活动类型、明确要求、评分设置、短原文及同课讨论或测验关联。`services/canvas_activity.py` 提取这些信号，`canvas_submissions.py` 结合个人提交证据判断状态。资料目录用同课 ID、正文及附件集合判定等价入口，保留每个模块位置、原始 URL 和访问限制。引用的目标不在当前页时，`services/library.py` 最多增加一次课程内查询。历史原文仍用原 ID 访问。API 层不解析课程说明，前端不自行判定是否必交。
- `services/materials.py` 统一划分 HTML 正文块，避免重复提取列表容器及其段落。`services/learning_materials.py` 按页补充本地附件，正文外的链接仅在首页展示，保留原证据位置。预览不访问 Canvas。
- 用户主动同步时，`services/canvas_import.py` 汇总同课文件链接并去重，批量核对本地原件，补查目录未列出的缺失附件。同步与单件保存共用 `services/canvas_attachments.py` 的链接、权限和 PDF 校验，网络调用归 Canvas 集成。阅读入口由 `MaterialInspector` 根据本地资料 ID 展示。书目文字不产生下载请求。
- `KnowledgeGraphPage → NewConceptDialog` 在 Knowledge 内选择原文并创建带引用的知识点。`shared/ui/Locator` 统一显示出处，`shared/api/learning.ts` 负责请求。点击引用后，Materials 通过 `anchor_id` 打开对应内容。
- `api/learning.py → services/library.py → persistence/library.py` 负责目录接口。契约在 `contracts/library.py`，服务选择有效分组和页码，PostgreSQL 按课程聚合当前版本、Canvas 元数据及模块引用。正文仅由 `services/learning_materials.py` 按需读取并校验所属课程和文件。写入知识点仍由 `services/learning_concepts.py` 处理。
- `backend/tests/test_architecture.py` 检查服务层不得导入 FastAPI/API，API 不得直接执行 SQL 或提交事务。

## 共用动效与滚动导航

- App 负责路由和切换课程。Materials 切课保留当前工作区，移除旧课程的引用参数。MaterialsPage 仅在当前标签页按课程 ID 记住手选的用途、模块、提交或清单视图。搜索和选中的资料不会跨课程带入。
- `shared/ui/motion.css` 定义时长、缓动、位移和减少动态效果下的行为。弹窗关闭由 `shared/ui/dismiss.ts` 等待真实退出动画，未启用动画时立即关闭。所有动效均为前端表现，不引入请求或业务计时器。
- `shared/ui/indicators.css` 定义导航行高和文本截断。选中项的 `FullName` 仅在标题被截断时提供独立浮层，无逐行监听。具体列表负责内容、原始 ID、选中与返回焦点。禁止通过缩短存储标题或裁掉来源正文适配布局。

## 后续维护重点

学习用例已拆成 `learning_materials.py`、`learning_concepts.py`、`learning_practice.py`；Canvas 用例已拆成 `canvas_access.py`、`canvas_import.py`、`canvas_catalog.py`。`api/learning.py` 和 `api/canvas.py` 只做请求协议与调用，未增加纯转发服务层。`contracts/schemas.py` 仍集中课程与学习的 API 模型，可在后续实际修改这些契约时按用途迁移；不要为了目录对称建立空层。

每个多文件功能或 Phase 完成前，按 `AGENTS.md` 进行架构审查。数据库读取变更继续做 PostgreSQL 查询数与执行计划检查；页面变更继续做浏览器操作、截图与原型对比。现有学习召回保留在 `learning_practice.py`，新路线练习有独立的 API、契约和服务；不新增通用仓储或空“记忆层”。
