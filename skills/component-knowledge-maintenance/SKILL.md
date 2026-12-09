---
name: component-knowledge-maintenance
description: Use when the user explicitly asks to organize or update a component's stored knowledge by comparing the current conversation, stored knowledge, and verified frontend/backend code, then submit proposed changes for review in the component details page.
---

# 组件知识整理

仅在用户明确要求整理指定页面或组件的知识时使用。证据来自当前 AI 助手会话、项目组件清单、相关实现和 MCP 存量。候选草稿须经用户明确批准后提交。普通讨论或代码修改不会自动触发。工具不可用或身份不能唯一定位时说明缺口，不用数据库、任意 HTTP 或 shell 绕过 MCP。

## 开始或续办

新任务先在当前任务工作目录直接运行技能的 `init_review_workspace.py`。使用脚本返回的绝对路径 `knowledge_dir`，以其目录名作为 `reviewRunId`。同一轮续办时直接打开原目录的 `progress.md`，交回用户时附目录路径。 [产物目录](references/review-checkpoints.md#产物目录)

### 更新待办

每轮以 `progress.md` 作为跨会话总账，初始化时生成[完整流程清单](references/progress-template.md)。初始化后用一句话记录用户要求达成的结果，确认页面和组件后填写范围。会话待办可以同步展示进度。盘点键、接口字段和证据留在 `inventory.json` 及取证文件。

- 完成一个阶段并核对结果后，立即在原条目打勾，再推进下一步。审批以明确批准为准。提交以成功响应或同一请求的回读确认结果为准，回读以核对一致为准。
- 等待审批、部分完成或受阻时保留未勾选，在原条目简记剩余事项或恢复条件。不适用的阶段留空并注明原因。基准变化导致已有结果失效时取消对应勾选。
- 新会话先核对总账中的任务目标、范围和已有产物，再从第一个可继续的未完成项推进。旧轮次按模板补齐缺失的总账或任务目标，只记录有依据的目标和完成状态。提交状态不明时先按草稿流程回读。
- 交回用户前核对并保存总账。明确要求发布时，在末尾追加「发布并核对生效版本」，核对后勾选。

## 1. 确认范围、核对登记并生成盘点清单

- 以前端项目的 **`components.registry.json` 为页面定位和整理范围的依据**。先按会话中的项目、页面线索运行 `build_registry_snapshot.py` 并保存输出，指定组件时传 `--component-id`。**`system_code`、`project_code`、`page_path` 必须取自脚本生成的 `registrySnapshot.pageIdentity`**。先只查看 `registryPath`、身份和组件索引。有歧义时针对候选核实注册表、配置或入口，再用脚本重跑。页面无法绑定注册表、指定组件未出现在其中或快照无效时，记录缺口并停止该目标，直到脚本确认定位。 [快照脚本及身份字段映射](references/coverage-bindings.md#确认页面身份)
- 用脚本身份精确查询 `PAGE`。已有登记时复用。确认是首次纳管的页面后，立即调用 MCP `register_page` 并回读，随后继续知识整理，无需单独审批页面注册。有旧路由记录时走原迁移流程。 [页面登记](references/coverage-bindings.md#页面登记)
- 页面已登记后，调用一次 MCP [`register_page_components`](references/contracts/register-page-components.md)，幂等登记该页面注册表里的全部组件，无需单独审批身份登记。保存工具返回的正式 ID 映射，供后续交互和联动候选使用。每个目标页面调用一次；即使只整理指定组件，整理和审批仍限于原盘点范围。 [批量登记组件](references/coverage-bindings.md#批量登记组件)
- 用脚本输出的 `registrySnapshot` 运行 `extract_review_clues.py --prepare` 生成 `inventory.json`。整页用 `--root page`，指定组件用其页面内 ID。保留模板生成的全部盘点键，包括通用 `INTERFACE` 及逐接口键。只维护注册表覆盖的页面和组件；未列出的内部模块仅供核对已注册目标的行为。 [本地盘点流程](references/review-checkpoints.md#1-生成和校验本地盘点)

### 组件标识

- 请求 `Identity.componentId` 和 `coveragePlan.components` 的键使用页面内组件标识，例如 `MetricsStrip`。
- `COMPONENT.content.componentId` 使用页面内组件标识。提交时必填，UPDATE 时后端据此核对身份。
- `INTERACTION.content.componentId` 使用组件数据库 ID。首次登记须先取得正式 ID，`new:component` 不可用于此字段。

## 2. 核对存量知识和实现

开始取证前必读[存量与取证规则](references/evidence.md)第 1–2 节，按其中的盘点口径和证据要求执行。

### 分派取证

生成 `inventory.json` 后，主 Agent 根据盘点键和入口线索建立[取证队列](references/bounded-evidence.md#2-派发与交接)。**深入读取源码前，有两个或更多互不依赖的任务就绪且子 Agent 工具可用时，主 Agent 必须调用工具，按可用席位启动多个子 Agent，再继续详细取证。** 依赖未齐时只补派发所需的线索，任务就绪后立即派发。只有一个轻量任务、任务须顺序执行或子 Agent 无法启动时，按原有预算和检查点顺序取证，并在待办中记录原因。

子 Agent 按任务分配独立上下文和结果文件，只回传简短摘要和路径。主 Agent 核验结果、更新待办并补发就绪任务。候选准备和校验按第 3 节分工，审批、MCP 提交和回读由主 Agent 负责。

### 核对实现和业务资料

总结知识前，用本地盘点脚本发现并读取涉及项目中的 `GLOSSARY.md`，采用其中定义的术语和业务口径。脚本查找 `.scratch` 中的 `spec.md` 和 `knowledge.md`，自动读取与页面同名的主题。其余主题按发现的路径核对相关性后选用。`issues/` 目录记录实施步骤，查找和读取时跳过整个目录。

词汇表提供术语定义，规格提供预期要求，现行行为以实现为证据，冲突逐项记录。

沿前端装配、状态、回调和请求追到后端路由、业务计算、查询、DTO、校验与序列化。分别列出直接接口、上游接口及新发现的接口。

首次整理先按页面汇总范围内的接口、指标和联动，再按组件记录用途、差异与关联。共享实现核对一次，逐组件复用证据。按[提取器示例](references/review-checkpoints.md)第 1 节收集线索，`--dto` 的接口键从当前盘点范围的 `requiredItems` 原样复制。对照相关实现纠正误报、补齐遗漏。

证据能支持结论时结束该项。静态证据不足且观测结果会影响处置时，再定向使用已有的只读观测。找不到可核对的具体来源时，记录缺口和补齐条件，继续其他项。

### 核对存量、交互图和待审草稿

用已核实的有序方法和服务地址调用 [read_component_knowledge](references/contracts/read-component-knowledge.md)，不传 meta。涉及交互与联动时，用 [read_component_interactions](references/contracts/interaction-graph.md) 读取当前或指定版本交互图，以版本图为取证基准。接口列表变化时，用更新后的有序清单重新读取，核对新接口及最新存量；首次基线使用新 `sourceRevision`。若获批候选或基准发生变化，重新校验和审批。

存量、交互图、明确版本正文和待审草稿统一使用同一 `reviewRunId` 请求[有界快照](references/contracts/bounded-read.md)，逐对象或字段查看。完整基准由本地脚本校验和比对。桥接不支持有界模式时先使用已有分页或明确版本工具，无法安全获取的正文记录为具体缺口。

读取失败不能视为无存量。复用对象时用 [search_knowledge_objects](references/contracts/search-knowledge-objects.md) 定位，再用 [read_knowledge_object_version](references/contracts/read-knowledge-object-version.md) 读取明确版本；[list_knowledge_object_versions](references/contracts/list-knowledge-object-versions.md) 仅用于定位历史。用 currentVersionId 判定提交工具，用实质存量判定全量或差量候选。用 [read_knowledge_draft](references/contracts/read-knowledge-draft.md) 检查唯一待审草稿及人工修订；遇到待审核草稿时，必读[草稿流程](references/draft-workflow.md)第 1 节，核对数量、类型、人工修订和基准冲突。

知识服务尚不可用时，继续使用本地盘点记录生成离线候选和缺口。存量状态写为待核对，保留已证实的源码事实。

## 3. 生成候选并完成校验

以总账中的本阶段为派发入口。子 Agent 工具可用时，主 Agent 必须调用工具派发下列任务，按产物依赖推进：

- **准备候选**。按组件或独立盘点范围分派子 Agent，各自把结果写入 `tasks/` 下的独立文件。主 Agent 核对证据和共享对象归属，将结果合并到同一份 `inventory.json`。
- **本地校验**。盘点和基准文件准备好后，派发子 Agent 执行本地校验，交回生成的 `submission.json`、校验结果和受阻项。
- **覆盖校验**。本地校验通过后，派发子 Agent 使用同一份 `submission.json` 中的 `coveragePlan` 执行覆盖校验，并将结果保存到本轮目录。

子 Agent 或所需工具不可用时，由主 Agent 执行可用的步骤，受阻项记在原账本条目。主 Agent 核对已校验的候选、范围和摘要，确认本地校验与覆盖校验对应同一份最终产物后，再勾选本阶段。续办时从首个缺失或失效的产物继续。

按[取证与候选规则](references/evidence.md)核对 COMPONENT、PAGE、FLOW、KNOWLEDGE、INTERFACE、APPLICABILITY、PAGE_FLOW、INTERACTION、COMPONENT_RELATION，以及工具返回的所有其他必查项。每个接口分别核对。INTERACTION 与 COMPONENT_RELATION 必须进入同一份 coveragePlan 的 items、discovery 和逐组件 review；交互候选导致计划变化时须重算 coverageDigest 并重新审批，不得在校验后单独追加。用同一份盘点记录串联存量身份及版本、证据、实质差异、处置、changeId 和缺口。组件无正式数据库 ID 时仍要查完本组件交互，已核实的交互标为待正式 ID。

优先用 `findings` 按盘点项填写现行行为、差异、证据和缺口。脚本生成盘点状态及候选关联。已发现的指标、字段和联动继续按证据填写专用记录，复杂候选可沿用原盘点格式。共享对象分配唯一候选归属。已核实但等待正式组件 ID 或共享版本时，在受阻项填写 `waitFor`，由脚本在 `deferred` 中提示续办。

本技能生成的新计划须按[结构化检查点](references/review-checkpoints.md)提供 discovery 和逐组件 review，兼容旧客户端的简式计划仅用于已有调用。

审批前必须通过[本地校验](references/review-checkpoints.md)，使用脚本生成的候选与摘要。服务基准传入后，脚本保留完整旧草稿的候选，并列出 `submissionReady`、`submissionBlocked` 和原因。

用 `extract_review_clues.py --check-plan inventory.json --contexts contexts.json` 加上与准备阶段相同的范围及取证参数，生成提交用的 `coveragePlan`。用产物中的 `coveragePlan` 调用 `validate_knowledge_coverage`，并从同一产物原样取出组件的 `request` 作为提交参数。首次基线的请求由脚本填入 `sourceRevision` 和有序 `interfaces`，正式版增量请求由脚本填入 `baseVersionId`。收到缺项报错时，按消息中的具体键修正 `inventory.json` 再重新生成。

完整覆盖计划或请求超出输出预算时，使用[大产物校验与提交](references/contracts/bounded-read.md#大产物校验与提交)的引用方式，沿用同一审批和基准核对步骤。

## 4. 展示候选并取得审批

准备审批汇总前必读[草稿流程](references/draft-workflow.md)第 3 节。涉及首次登记时，必读第 2 节的临时 ID 映射与交互限制。

只读取证在同一任务内推进。向用户确认前核实证据支持实际结论，只为本批可提交组件申请审批。所有范围内盘点项都有结论或具体缺口后，按结果汇报：

- **完整候选待审批**。展示逐项结论、基准、changeId、操作、实质内容和证据、覆盖校验码，以及是否建立登记或替换草稿。
- **部分候选待审批**。附同样的汇总，逐项列出受阻证据、具体缺口和补齐条件，明确要求批准部分提交。
- **无实质差异**。逐项给出依据，记录零候选，保留已有草稿。
- **受阻需补充**。说明已完成的盘点、待补证据及所需信息或外部条件。

## 5. 提交前复核候选和基准

提交和回读前必读[草稿流程](references/draft-workflow.md)第 3–4 节及对应工具契约。首次和增量示例见第 5–6 节。使用 `--approved-digest` 重跑本地校验，重新读取并核对获批基准、接口列表及待审草稿。基准和候选均未变化时无需重复确认；有变化时重新校验和审批。

## 6. 逐组件提交草稿

- 无正式版本时用 [submit_initial_knowledge_draft](references/contracts/submit-initial-knowledge-draft.md)，已有正式版本时用 [submit_knowledge_draft](references/contracts/submit-knowledge-draft.md)。
- 交互与联动单独取证时，先用 [read_component_interactions](references/contracts/interaction-graph.md) 读取交互图，再用 [submit_interaction_candidates](references/contracts/interaction-graph.md) 提交同组候选。首次整理使用批量登记取得的组件数据库 ID。联动的 `interactionId` 必须等于同批 INTERACTION 候选的 `objectId`（CREATE 用 `new:` 临时键），禁止自环。批量登记暂不可用且依赖正式 ID 时，按 `waitFor` 保留证据和恢复条件。
- 提交使用同一份 `coveragePlan`、`coverageDigest`、`approvalToken` 和 `expectedPendingDraft`。令牌由该计划的覆盖校验签发，令牌与计划不匹配时桥接层拒绝。按依赖顺序逐组件提交和回读。

## 7. 回读草稿并核对提交内容

用 `read_knowledge_draft` 回读并逐字段对照实际发送的 Change，核实身份、基准、服务允许的 ID 映射和问题列表。正式 ID 使已取证的交互可以入稿时，继续只读准备后续候选，更新基准和覆盖校验后进入审批。

## 8. 汇报结果

汇报已提交变更时，逐项对照实际发送的候选与服务端回读的草稿。以回读正文说明实际保存了哪些变更，并附草稿状态和审核链接。只有回读一致的条目才标为已核对。回读失败或内容不一致时，说明待核实项，以及可核对的预期值和实际值。

无实质变更时汇报盘点依据和零候选结论。仍待审批或受阻的事项注明当前状态和继续条件。用组件名称和业务用语汇报，并附本轮目录路径供续办。用户需要核对提交细节时再附工具名和参数。

### 明确要求发布时

发布必须由用户明确批准。可在详情页确认，也可在用户明确要求发布后用 [publish_approved_draft](references/contracts/knowledge-ingestion.md) 执行，工具要求 `confirmPublish=true` 与校验令牌。入库链路、18 张表写入路径与基础表核验工具见 [knowledge-ingestion](references/contracts/knowledge-ingestion.md)。交互回写后仍以交互图版本对象为验证基准。legacy 只读工具用于核验，写工具只用于基础数据准备且需管理开关，禁止任意 HTTP 绕过。
