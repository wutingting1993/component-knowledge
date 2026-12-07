---
name: component-knowledge-maintenance
description: Use when the user explicitly asks to organize or update a component's stored knowledge by comparing the current conversation, stored knowledge, and verified frontend/backend code, then submit proposed changes for review in the component details page.
---

# 组件知识整理

仅在用户明确要求整理指定页面或组件的知识时使用。会话就是 AI 助手会话：整理从当前会话、项目组件清单、相关实现和 MCP 存量取证，先汇总候选供用户审批，经明确批准后才提交候选草稿。发布仍由用户在详情页确认。普通讨论或代码修改不会自动触发。工具不可用或身份不能唯一定位时说明缺口，不用数据库、任意 HTTP 或 shell 绕过 MCP。

向用户汇报时，用组件名称和业务用语说明查到了什么、建议改什么、还缺什么信息。工具名和参数用于执行，用户需要核对提交细节时再附上。

## 术语：三处 componentId

- 请求 Identity.componentId、coveragePlan.components 的键：页面内组件标识，例如 `MetricsStrip`。
- `COMPONENT.content.componentId`：页面内组件标识；提交场景必填，UPDATE 时后端用它核对身份一致性。
- `INTERACTION.content.componentId`：组件数据库 ID，不得为 `new:component`；首次登记须先取得登记 ID 再提交交互。

## 1. 定位并建立盘点清单

从当前会话和实际装配确认目标项目和页面。先运行[会话组件快照脚本](references/coverage-bindings.md)，从项目根目录发现运行配置、页面入口、注册表和组件源码。遇到同名候选时按路由、装配或元数据核实，再传入实际路径。以相对前端项目根目录的源文件路径作为 `pagePath`。空库首次整理默认以整页为入口 `--root page`，明确指定子树时用组件 ID。按[本地盘点流程](references/review-checkpoints.md)在本地生成必查清单，子组件优先。未登记的内部模块也作为实际行为证据，旧绑定仅用作用户认可的备用来源。

用 `list_legacy_records` 查 `PAGE`，按 `system_code`、`project_code`、`page_path` 精确匹配。按结果继续：

| 结果 | 下一步 |
| --- | --- |
| 命中页面 | 复用登记，构建快照和盘点范围。 |
| 查询成功但无记录 | 核对页面身份和已知旧路由。确认有同页旧记录时，先报告并等迁移确认。确认未登记时，获明确授权后调用 [register_page](references/contracts/register-page.md) 登记并回读。等待期间继续本地取证。 |
| `read_component_knowledge` 返回 `10100` | 回到本表核对页面身份。复用同一身份已成功的 `PAGE` 查询结果。已有登记但结果矛盾时记录缺口，不重复登记。 |
| MCP 返回 `10000` | 核对当前调用的必填参数、类型和字段白名单。找到具体错误后修正再试。仍无明确修正依据时记录缺口，继续独立取证，不轮换实体试探。 |

取证前列出可见 TODO（定位、取证、校验、审批、提交回读、汇报），更新进度并记录受阻项。

## 2. 读取存量并沿实现取证

开始取证前必读[存量与取证规则](references/evidence.md)第 1–2 节，按其中的盘点口径和证据要求执行。

总结知识前，用本地盘点脚本发现并读取涉及项目中的 `GLOSSARY.md`，采用其中定义的术语和业务口径。脚本查找 `.scratch` 中的 `spec.md` 和 `knowledge.md`，自动读取与页面同名的主题。其余主题按发现的路径核对相关性后选用。`issues/` 目录记录实施步骤，查找和读取时跳过整个目录。

知识服务尚不可用时，继续使用本地盘点记录生成离线候选和缺口。存量状态写为待核对，保留已证实的源码事实。词汇表提供术语定义，规格提供预期要求，现行行为以实现为证据，冲突逐项记录。

同批读取路径已知且互不依赖的文件。先从组件入口定位并同批读已知的 hook、API 封装和类型。确认实际接口后，同批读已定位的 Controller、Service、Mapper 和 DTO。下一批只跟进本批发现且会影响盘点结论的依赖。各阶段在触发时读取对应章节和工具契约。

沿前端装配、状态、回调和请求追到后端路由、业务计算、查询、DTO、校验与序列化。分别列出直接接口、上游接口及新发现的接口。用已核实的有序方法和服务地址调用 [read_component_knowledge](references/contracts/read-component-knowledge.md)，不传 meta。涉及交互与联动时，用 [read_component_interactions](references/contracts/interaction-graph.md) 读取当前或指定版本交互图，以版本图而非旧表为取证基准。接口列表变化时，用更新后的有序清单重新读取，核对新接口及最新存量；首次基线使用新 sourceRevision。若候选或基准已经获批且发生变化，重新校验和审批。

首次整理先按页面汇总范围内的接口、指标和联动，再按组件记录用途、差异与关联。共享实现核对一次，逐组件复用证据。按[提取器示例](references/review-checkpoints.md)第 1 节收集线索，`--dto` 的接口键从当前盘点范围的 `requiredItems` 原样复制。对照相关实现纠正误报、补齐遗漏。

证据能支持结论时结束该项。静态证据不足且观测结果会影响处置时，再定向使用已有的只读观测。找不到可核对的具体来源时，记录缺口和补齐条件，继续其他项。

读取失败不能视为无存量。复用对象时用 [search_knowledge_objects](references/contracts/search-knowledge-objects.md) 定位，再用 [read_knowledge_object_version](references/contracts/read-knowledge-object-version.md) 读取明确版本；[list_knowledge_object_versions](references/contracts/list-knowledge-object-versions.md) 仅用于定位历史。用 currentVersionId 判定提交工具，用实质存量判定全量或差量候选。用 [read_knowledge_draft](references/contracts/read-knowledge-draft.md) 检查唯一待审草稿及人工修订；遇到待审核草稿时，必读[草稿流程](references/draft-workflow.md)第 1 节，核对数量、类型、人工修订和基准冲突。

## 3. 逐项判定并验证覆盖

按[取证与候选规则](references/evidence.md)核对 COMPONENT、PAGE、FLOW、KNOWLEDGE、INTERFACE、APPLICABILITY、PAGE_FLOW、INTERACTION、COMPONENT_RELATION，以及工具返回的所有其他必查项。每个接口分别核对。INTERACTION 与 COMPONENT_RELATION 必须进入同一份 coveragePlan 的 items、discovery 和逐组件 review；交互候选导致计划变化时须重算 coverageDigest 并重新审批，不得在校验后单独追加。用同一份盘点记录串联存量身份及版本、证据、实质差异、处置、changeId 和缺口。组件无正式数据库 ID 时仍要查完本组件交互，已核实的交互标为待正式 ID。

优先用 `findings` 按盘点项填写现行行为、差异、证据和缺口。脚本生成盘点状态及候选关联。已发现的指标、字段和联动继续按证据填写专用记录，复杂候选可沿用原盘点格式。共享对象分配唯一候选归属。已核实但等待正式组件 ID 或共享版本时，在受阻项填写 `waitFor`，由脚本在 `deferred` 中提示续办。

本技能生成的新计划须按[结构化检查点](references/review-checkpoints.md)提供 discovery 和逐组件 review，兼容旧客户端的简式计划仅用于已有调用。

审批前必须通过[本地校验](references/review-checkpoints.md)，使用脚本生成的候选与摘要。向用户确认前核实证据支持实际结论。服务基准传入后，脚本保留完整旧草稿的候选，并列出 `submissionReady`、`submissionBlocked` 和原因。只为本批可提交组件申请提交审批，再按提交协议获取 approvalToken。

## 4. 连续推进至交回节点

准备审批汇总前必读[草稿流程](references/draft-workflow.md)第 3 节。涉及首次登记时，必读第 2 节的临时 ID 映射与交互限制。

只读取证在同一任务内推进。所有范围内盘点项都有结论或具体缺口后，按结果汇报：

- **完整候选待审批**。展示逐项结论、基准、changeId、操作、实质内容和证据、覆盖校验码，以及是否建立登记或替换草稿。
- **部分候选待审批**。附同样的汇总，逐项列出受阻证据、具体缺口和补齐条件，明确要求批准部分提交。
- **无实质差异**。逐项给出依据，记录零候选，保留已有草稿。
- **受阻需补充**。说明已完成的盘点、待补证据及所需信息或外部条件。

## 5. 获批后提交与回读

提交和回读前必读[草稿流程](references/draft-workflow.md)第 3–4 节及对应工具契约。首次和增量示例见第 5–6 节。使用 `--approved-digest` 重跑本地校验，并按草稿流程重新读取、核对获批基准、接口列表及待审草稿。基准和候选均未变化时无需重复确认。无正式版本用 [submit_initial_knowledge_draft](references/contracts/submit-initial-knowledge-draft.md)，已有正式版本用 [submit_knowledge_draft](references/contracts/submit-knowledge-draft.md)。交互与联动单独取证时先用 [read_component_interactions](references/contracts/interaction-graph.md) 读取交互图，再用 [submit_interaction_candidates](references/contracts/interaction-graph.md) 提交同组候选；交互归属必须写成正式组件数据库 ID，联动的 interactionId 必须等于同批 INTERACTION 候选的 objectId（CREATE 用 `new:` 临时键），禁止自环。提交同一份 coveragePlan、coverageDigest、approvalToken 和 expectedPendingDraft；令牌与计划不匹配时桥接层拒绝。按依赖顺序逐组件提交和回读。

用 `read_knowledge_draft` 回读并逐字段对照实际发送的 Change，核实身份、基准、服务允许的 ID 映射和问题列表。正式 ID 使已取证的交互可以入稿时，继续只读准备后续候选，更新基准和覆盖校验后进入审批。最终汇报逐项结论、已提交变更、草稿状态与审核链接，以及遗留事项。发布必须由用户明确批准：可在详情页确认，也可在用户明确要求发布后用 [publish_approved_draft](references/contracts/knowledge-ingestion.md) 执行，工具要求 `confirmPublish=true` 与校验令牌。入库链路、18 张表写入路径与基础表核验工具见 [knowledge-ingestion](references/contracts/knowledge-ingestion.md)。交互回写后仍以交互图版本对象为验证基准；legacy 只读工具用于核验，写工具只用于基础数据准备且需管理开关，禁止任意 HTTP 绕过。
