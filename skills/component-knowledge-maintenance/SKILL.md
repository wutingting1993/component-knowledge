---
name: component-knowledge-maintenance
description: Use when the user explicitly asks to organize or update a component's stored knowledge by comparing the current conversation, stored knowledge, and verified frontend/backend code, then submit proposed changes for review in the component details page.
---

# 组件知识整理

仅在用户明确要求整理指定页面或组件的知识时使用。证据来自当前 AI 助手会话、项目组件清单、相关实现和 MCP 存量。候选草稿须经用户明确批准后提交。普通讨论或代码修改不会自动触发。工具不可用或身份不能唯一定位时说明缺口，不用数据库、任意 HTTP 或 shell 绕过 MCP。

## 开始或续办

`server.py` 位于技能根目录，其他 Python 脚本位于 `script/`。按当前 shell 使用[完整命令示例](references/review-checkpoints.md#1-生成和校验本地盘点)初始化和定位，使用初始化返回的绝对路径 `knowledge_dir`，以其目录名作为 `reviewRunId`。开始时在 `progress.md` 记录实际使用的技能根和发布版本或修订；版本未知时记为未知，并记录 shell 和当前 MCP 工具声明中的相关能力。同一轮续办复用原目录，交回用户时附目录路径。

命令中的 `${xxx}` 是给模型的占位符。执行前从任务上下文、已核实的路径或上一步输出填入实际值，将替换后的命令交给 shell。

### 更新待办

每轮以 `progress.md` 作为跨会话总账，初始化时生成[完整流程清单](references/progress-template.md)。初始化后用一句话记录用户要求达成的结果，确认页面和组件后填写范围。会话待办可以同步展示进度。盘点键、接口字段和证据留在 `inventory.json` 及取证文件。

- 完成一个阶段并核对结果后，立即在原条目打勾，再推进下一步。审批以明确批准为准。提交以成功响应或同一请求的回读确认结果为准，回读以核对一致为准。
- 每次取得有界 MCP 响应，先保存响应描述并[归档到本轮目录](references/review-checkpoints.md#归档-mcp-快照)，再发起下一次读取。行内取证每完成一个共享接口或盘点键，立即写入 `inventory.json` 或本轮证据文件。续办先查快照索引和已落盘结论。
- 等待审批、部分完成或受阻时保留未勾选，在原条目简记剩余事项或恢复条件。不适用的阶段留空并注明原因。基准变化导致已有结果失效时取消对应勾选。
- 新会话先核对总账中的任务目标、范围和已有产物，再从第一个可继续的未完成项推进。旧轮次按模板补齐缺失的总账或任务目标，只记录有依据的目标和完成状态。提交状态不明时先按草稿流程回读。
- 交回用户前核对并保存总账。明确要求发布时，在末尾追加「发布并核对生效版本」，核对后勾选。

## 1. 确认范围、核对登记并生成盘点清单

- 以前端项目的 **`components.registry.json` 为页面定位和整理范围的依据**。用前端根目录和页面名两个位置参数运行定位脚本，将完整快照保存为 `registry.json`。指定组件时传 `--component-id`。

  ```sh
  python3 "${skill_root}/script/build_registry_snapshot.py" \
    "${frontend_root}" "${page_name}" \
    --component-id "${component_id}" \
    --output "${knowledge_dir}/registry.json"
  ```

  **`system_code`、`project_code`、`page_path` 必须取自 `registrySnapshot.pageIdentity`**。先只查看 `registryPath`、身份和组件索引。有歧义时核实注册表、配置或入口，再重跑。页面无法绑定注册表、指定组件未登记在注册表或快照无效时，记录缺口并停止该目标，直至定位成功。 [身份字段映射](references/coverage-bindings.md#确认页面身份)
- 用脚本身份精确查询 `PAGE`。已有登记时复用。确认是首次纳管的页面后，立即调用 MCP `register_page`，使用成功响应中的持久化页面详情继续知识整理，无需单独审批页面注册。有旧路由记录时走原迁移流程。 [页面登记](references/coverage-bindings.md#页面登记)
- 用脚本生成的完整 `registry.json` 运行 `extract_review_clues.py --prepare` 生成 `inventory.json`。整页用 `--root page`，指定组件用其页面内 ID。保留模板生成的全部盘点键，包括通用 `INTERFACE` 及逐接口键。只维护注册表覆盖的页面和组件；未列出的内部模块仅供核对已注册目标的行为。 [本地盘点流程](references/review-checkpoints.md#1-生成和校验本地盘点)

### 组件标识

- 请求 `Identity.componentId` 和 `coveragePlan.components` 的键使用页面内组件标识，例如 `MetricsStrip`。
- `COMPONENT.content.componentId` 使用页面内组件标识。提交时必填，UPDATE 时后端据此核对身份。
- `INTERACTION.content.componentId` 使用组件数据库 ID。首次登记须先取得正式 ID，`new:component` 不可用于此字段。

## 2. 核对存量知识和实现

开始取证前必读[存量与取证规则](references/evidence.md)第 1–2 节，按其中的盘点口径和证据要求执行。

### 分派取证

生成 `inventory.json` 后，先从注册表和实际调用确定组件入口及有序接口清单。核实页面登记和接口清单后，每个目标页面按[当前 MCP 声明](references/coverage-bindings.md#批量登记组件)选择随登记取得基准，或登记后分别读取目标组件基准。保存正式 ID、登记状态和逐组件基准。已核实无接口时传空数组，接口清单尚未知时继续本地取证。单组件默认由主 Agent 取证。前端按状态、请求和刷新链路核对，后端按路由、字段来源和约束核对。独立任务就绪且并发能缩短等待时，按[取证队列](references/bounded-evidence.md#2-派发与交接)分派。审批、MCP 提交和回读由主 Agent 负责。

### 核对实现和业务资料

总结知识前，用本地盘点脚本发现并读取涉及项目中的 `GLOSSARY.md`，采用其中定义的术语和业务口径。脚本查找 `.scratch` 中的 `spec.md` 和 `knowledge.md`，自动读取与页面同名的主题。其余主题按发现的路径核对相关性后选用。`issues/` 目录记录实施步骤，查找和读取时跳过整个目录。

词汇表提供术语定义，规格提供预期要求，现行行为以实现为证据，冲突逐项记录。

沿前端装配、状态、回调和请求追到后端路由、业务计算、查询、DTO、校验与序列化。分别列出直接接口、上游接口及新发现的接口。

首次整理先按页面汇总范围内的接口、指标和联动，再按组件记录用途、差异与关联。共享实现核对一次，逐组件复用证据。按[提取器示例](references/review-checkpoints.md)第 1 节收集线索，`--dto` 的接口键从当前盘点范围的 `requiredItems` 原样复制。模型自动阅读 DTO、序列化配置、回调写入点和消费方，核实线索并补齐遗漏。源码不足时由模型记录具体缺口并继续其他项，用户只审批候选。

证据能支持结论时结束该项。静态证据不足且观测结果会影响处置时，再定向使用已有的只读观测。找不到可核对的具体来源时，记录缺口和补齐条件，继续其他项。

### 核对存量、交互图和待审草稿

直接使用批量登记返回的组件基准快照。接口清单变化、合并基准缺失或续办需刷新时，用已核实的有序方法和服务地址调用 [read_component_knowledge](references/contracts/read-component-knowledge.md)，不传 meta。涉及交互与联动时，优先使用同一基准中的交互和联动；需要明确版本的交互图或基准不足时用 [read_component_interactions](references/contracts/interaction-graph.md)。接口清单变化后首次基线使用新 `sourceRevision`。若获批候选或基准发生变化，重新校验和审批。

组件登记的新建或复用状态只说明身份变化。基准确认没有实质存量且 `pendingDraftIds` 为空时，按证据逐类盘点，直接生成全量首版候选。仅对存在的相关知识对象做存量比较，按稳定身份复用已有共享对象。

存量、交互图、明确版本正文和待审草稿统一使用同一 `reviewRunId` 请求[有界快照](references/contracts/bounded-read.md)，逐对象或字段查看。完整基准由本地脚本校验和比对。桥接不支持有界模式时先使用已有分页或明确版本工具，无法安全获取的正文记录为具体缺口。

读取失败不能视为无存量。复用对象时用 [search_knowledge_objects](references/contracts/search-knowledge-objects.md) 定位，再用 [read_knowledge_object_version](references/contracts/read-knowledge-object-version.md) 读取明确版本；[list_knowledge_object_versions](references/contracts/list-knowledge-object-versions.md) 仅用于定位历史。用 currentVersionId 判定提交工具，用实质存量判定全量或差量候选。根据基准的 `pendingDraftIds` 判断待审状态。空数组直接继续；存在唯一待审草稿时，用 [read_knowledge_draft](references/contracts/read-knowledge-draft.md) 核对正文及人工修订；存在待审核草稿时，必读[草稿流程](references/draft-workflow.md)第 1 节，核对数量、类型、人工修订和基准冲突。

知识服务尚不可用时，继续使用本地盘点记录生成离线候选和缺口。存量状态写为待核对，保留已证实的源码事实。

## 3. 生成候选并完成校验

主 Agent 合并已经核实的盘点、存量基准和候选，执行本地校验与 MCP 覆盖校验。续办从总账中首个缺失或失效的产物继续。修正候选正文时复用仍有效的取证。

按[取证与候选规则](references/evidence.md)核对 COMPONENT、PAGE、FLOW、KNOWLEDGE、INTERFACE、APPLICABILITY、PAGE_FLOW、INTERACTION、COMPONENT_RELATION，以及工具返回的所有其他必查项。每个接口分别核对。INTERACTION 与 COMPONENT_RELATION 必须进入同一份 coveragePlan 的 items、discovery 和逐组件 review；交互候选导致计划变化时须重算 coverageDigest 并重新审批，不得在校验后单独追加。用同一份盘点记录串联存量身份及版本、证据、实质差异、处置、changeId 和缺口。组件无正式数据库 ID 时仍要查完本组件交互，已核实的交互标为待正式 ID。

优先用 `findings` 按盘点项填写现行行为、差异、证据和缺口。脚本生成盘点状态及候选关联。已发现的指标、字段和联动继续按证据填写专用记录，复杂候选可沿用原盘点格式。共享对象分配唯一候选归属。已核实但等待正式组件 ID 或共享版本时，在受阻项填写 `waitFor`，由脚本在 `deferred` 中提示续办。

本技能生成的新计划须按[结构化检查点](references/review-checkpoints.md)提供 discovery 和逐组件 review，兼容旧客户端的简式计划仅用于已有调用。

审批前必须通过[本地校验](references/review-checkpoints.md)，使用脚本生成的候选与摘要。服务基准传入后，脚本保留完整旧草稿的候选，并列出 `submissionReady`、`submissionBlocked` 和原因。

填写正文前查看本轮对象的[简短示例](references/review-checkpoints.md#候选正文)。复用准备阶段的参数，执行 `extract_review_clues.py --check-plan inventory.json --contexts contexts.json --output submission.json`。脚本检查覆盖和候选正文，并从基准生成提交请求。收到字段错误时修正原盘点并重跑，按本次成功输出的路径和摘要继续。

将本次成功生成的 `submission.json` 原样复制到可提交组件基准快照返回的 `submissionPath`，使用 [validate_knowledge_artifact](references/contracts/bounded-read.md#validate_knowledge_artifact) 签发令牌。核对返回的两个摘要与本轮输出一致。旧调用仍可内联完整计划。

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

- 使用同一份获批文件，通过 [submit_knowledge_artifact](references/contracts/bounded-read.md#submit_knowledge_artifact) 按依赖顺序提交并回读。桥接层从产物选择首次基线或正式版增量请求，并携带产物中的待审草稿基准。
- 联动的 `interactionId` 必须等于同批 INTERACTION 的 `objectId`，CREATE 使用 `new:` 临时键，禁止自环。首次整理用批量登记取得的正式组件 ID。登记暂不可用时按 `waitFor` 保留已核实的证据和恢复条件。

## 7. 回读草稿并核对提交内容

用 `read_knowledge_draft` 回读并逐字段对照实际发送的 Change，核实身份、基准、服务允许的 ID 映射和问题列表。正式 ID 使已取证的交互可以入稿时，继续只读准备后续候选，更新基准和覆盖校验后进入审批。

## 8. 汇报结果

汇报已提交变更时，逐项对照实际发送的候选与服务端回读的草稿。以回读正文说明实际保存了哪些变更，并附草稿状态和审核链接。只有回读一致的条目才标为已核对。回读失败或内容不一致时，说明待核实项，以及可核对的预期值和实际值。

无实质变更时汇报盘点依据和零候选结论。仍待审批或受阻的事项注明当前状态和继续条件。用组件名称和业务用语汇报，并附本轮目录路径供续办。用户需要核对提交细节时再附工具名和参数。

### 明确要求发布时

发布后按选中变更汇报实际修改，单列随首版形成的基线版本和已发布但仍待确认的规则。发布必须由用户明确批准。可在详情页确认，也可在用户明确要求发布后用 [publish_approved_draft](references/contracts/knowledge-ingestion.md) 执行，工具要求 `confirmPublish=true` 与校验令牌。入库链路、18 张表写入路径与基础表核验工具见 [knowledge-ingestion](references/contracts/knowledge-ingestion.md)。交互回写后仍以交互图版本对象为验证基准。legacy 只读工具用于核验，写工具只用于基础数据准备且需管理开关，禁止任意 HTTP 绕过。
