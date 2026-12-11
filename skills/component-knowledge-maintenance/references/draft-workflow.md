# 草稿准备、审批与回读

## 1. 草稿状态与提交方式

上下文读取结果中的 pendingDraftIds 为空时可新建；有一个 ID 时先用 read_knowledge_draft 读取完整候选、预览及人工修改，保留仍有效的候选并合并本次证据，以当前正式版为基准提交完整累计候选。旧基准上的人工修订必须核对到新基准，无法确认冲突时停止提交。两个及以上 ID 表示有多条存量草稿，提示用户先处理。仅有一份草稿时先读取并确认类型；恢复草稿不可按普通草稿替换。读取失败或缺少 pendingDraftIds 时暂停提交。无实质变更保留现有草稿。有正式版本时按 [submit_knowledge_draft](contracts/submit-knowledge-draft.md) 提交；无正式版本时按 [submit_initial_knowledge_draft](contracts/submit-initial-knowledge-draft.md) 提交，即使旧上下文已有知识也走基线草稿。首次读取与提交的接口列表须完全相同且顺序一致，使用读取返回的 `sourceRevision`；读和提交都**不传 meta**，meta 派生说明只放候选，避免后端将其作为已确认原始基线。重试相同内容沿用 `requestId`，改内容则换新 ID；基准/快照变化时重新读取和比较，不静默复用旧候选。交互与联动候选必须在同一份 coveragePlan 内完成盘点与校验，计划变化须重算 coverageDigest、重新取得 approvalToken 并重新审批；三个 submit 工具都必须显式传 approvalToken。工具用法见 [interaction-graph](contracts/interaction-graph.md)。

本地生成提交计划时，按对象类型和对象 ID 合并完整旧草稿。新提案和旧草稿涉及不同对象时保留两者，同一对象的相同变更保留旧条目及其证据。发现正文、操作、版本、确认状态或原子组冲突时，列出冲突字段并暂停该组件。由用户先确认冲突处理并形成可合并的草稿基准，再重新校验。其他独立组件可继续。获批产物的 `approvedPending` 保存旧草稿业务快照，并纳入 `reviewDigest`。

## 2. 未登记组件的首次提交

技能先用 [register_page_components](contracts/register-page-components.md) 取得页面全部组件的正式 ID，再按相同身份读取本轮目标的基准。即使组件刚登记，只要没有正式版本，仍使用首次基线工具。组件正文以已登记 ID 提出 `UPDATE`，同批交互和联动可直接填写登记结果中的正式 ID。以下临时键流程用于仍以首次草稿建立组件登记的既有调用。

仅当 MCP 成功返回 `registrationObjectId: "new:component"`、无正式版本、`pendingDraftIds=[]` 且有 `sourceRevision` 时，使用未登记组件分支。页面或接口共享知识仍按已返回的身份和版本盘点。已有组件登记时继续使用数据库 ID。读取失败或缺少登记标识时，不自行构造临时组件身份。

用首次提交工具传原始 `sourceRevision` 和同一有序接口列表。组件正文候选使用 `COMPONENT CREATE`，`objectId` 为 `new:component`，两项版本字段均为 null，`content.componentId` 仍为页面内组件 ID。指向新组件的 `APPLICABILITY.content.targetId`（仅当 targetType 为 COMPONENT）和 `COMPONENT_RELATION.content.targetComponentId` 可用同一临时键。本组件的 INTERACTION.content.componentId 必须使用正式数据库 ID。首次登记前仍要查完交互证据，标为已取证、待正式 ID。登记及回读后，用正式 ID 重读基准和现有草稿，合并交互及其依赖候选，重新校验并取得审批。其他对象按自身契约填写。首次草稿保存时建立组件登记，草稿随后被丢弃时登记保留。遇基准冲突时重新读取，再按最新登记和草稿合并规则处理。

通过 MCP 回读草稿，核对四项业务身份、正式组件数据库 ID 和 `beforeObjects` 中的 COMPONENT 身份。对实际发送的候选副本应用契约映射，比较 `CREATE → UPDATE`、组件对象 ID 和目标引用，按 changeId 核对其他字段。把登记后重读的基准交给[本地续办校验](review-checkpoints.md#续办已核实的候选)，按可续办清单复用首轮证据。只复核正式 ID、变动的证据和受影响的候选，再更新盘点记录、校验和审批。

## 3. 提交前汇总与用户审批

准备完整候选并核对覆盖后，在当前会话向用户汇报组件、基准、拟新增或修改的对象、关联及实质内容、关键证据、缺口和现有草稿是否会被替换。未登记组件须说明提交会同步建立组件登记。待用户明确批准这份汇总后，才使用 `submit_initial_knowledge_draft` 或 `submit_knowledge_draft` 工具保存草稿。发起整理的指令、沉默或超时不构成审批。逐项标注 changeId、对象、操作、实质变化和证据。替换草稿时标明保留的人工修订和本次差异，复杂字段可附完整候选。仅部分有证据时，明确审批仅覆盖已核实候选，并列出未纳入项和原因。全部因缺证据无法提交时报告受阻。证据充分且无实质差异时直接汇报。

审批前逐项检查内容。派生指标有明确公式，直接展示及公式引用的基础指标都有可追溯的统计口径或具体缺口。联动盘点覆盖触发当前组件的来源和当前组件影响的目标。每个接口有逐字段梳理结果和独立的入稿判定。覆盖校验通过后仍须完成这些内容检查。

审批绑定已展示的候选和基准。等待期间只开展只读核对。提交前重新读取基准和待审核草稿，核对版本、sourceRevision（首次基线）以及适用时的草稿 ID、修订号和内容。若基准、已有草稿或拟提交内容发生变化，重新核对、汇总并取得审批。默认通过 [submit_knowledge_artifact](contracts/bounded-read.md#submit_knowledge_artifact) 提交，`expectedPendingDraft` 从获批产物中的请求读取，令牌使用同一产物的校验结果。内联提交显式传入 `expectedPendingDraft` 与 `approvalToken`。无待审核草稿时草稿基准为 `{}`，否则为 `{id, revision}`。遇 10102 或 10111 时重新读取并评估审批是否仍有效。

若要重跑本地校验，使用生成获批产物时的原输入以及当时保存的 `contexts.json`。以下示例将 `approved_review_digest` 设为用户获批产物的 `reviewDigest`。实际使用时保留该轮已用的主题、源码或 DTO 参数。新取得的服务基准仍用下方独立命令比对。

```sh
python3 "${skill_root}/script/extract_review_clues.py" \
  --snapshot "${knowledge_dir}/registry.json" --frontend-root "${frontend_root}" \
  --root "${component_id}" --evidence-root "${repo_root}" \
  --check-plan "${knowledge_dir}/inventory.json" --contexts "${knowledge_dir}/contexts.json" \
  --approved-digest "${approved_review_digest}" --output "${knowledge_dir}/submission-rechecked.json"
```

将新读取的成功 MCP 上下文保存为 JSON。以下命令使用[准备阶段的变量](review-checkpoints.md#1-生成和校验本地盘点)。将 `approved_coverage_digest` 设为获批产物中的 `coverageDigest`。每次提交前执行。

```shell
python3 "${skill_root}/script/check_submission_baseline.py" \
  --plan "${knowledge_dir}/coverage-plan.json" \
  --digest "${approved_coverage_digest}" --component "${component_id}" \
  --context "${knowledge_dir}/fresh-context.json"
```

`coverage-plan.json` 保存本地产物的 `coveragePlan` 对象。`--digest` 使用该产物的 `coverageDigest`。首次基线重读须沿用获批计划中的有序接口。若有唯一待审草稿，加传 `--approved-pending` 与 `--pending`，分别保存获批产物 `approvedPending` 中对应组件的快照和提交前新回读的草稿。脚本核对覆盖摘要、正式或首次基准及待审草稿快照。MCP 读取、接口清单核对和审批仍由执行者完成。

整页整理在第一次审批前给每个共享对象指定唯一候选归属。其他组件只引用已取得的正式对象版本。同批尚未发布的草稿不能作为 LINK 或 UPGRADE_REFERENCE 的目标。可以先完成独立草稿，再等待依赖对象发布；发现任一受影响请求的身份、版本或内容变化后，重建剩余计划并重新校验审批。组件装配顺序只用于盘点，提交顺序按可用的对象依赖确定。

可用 `--batch-context batch-context.json` 替代单组件参数。该文件按组件 ID 保存 `context`，若存在待审草稿，再附 `pending` 和 `approvedPending`。脚本输出可继续复核的 ready 组件和 blocked 原因，任一组件受阻则返回非零。受阻项不能提交。脚本不会发送 MCP 请求，提交每一项前仍须重新取得其当前基准。已在审批计划内标记等待发布的对象依赖，取得正式版本后纳入新的审批计划。

提交超时或响应不明时，先通过 MCP 查询并回读可能已保存的草稿，按 requestId 和完整候选确认结果。若仍无法确认，才以同一个 requestId 和完全相同的请求幂等重试。已由本次请求建立的登记按首次登记规则核对。草稿保存后仍需回读校验。发布必须由用户明确批准：可在详情页确认，也可在会话中明确要求后用 `publish_approved_draft` 执行；后者必须显式传 `approvalToken`、`confirmPublish=true` 与当前 `revision`。令牌按 `(componentId, draftId)` 一次性消费，同一计划的其他组件可复用同一令牌继续发布。

## 4. 核对草稿并告知用户

提交前逐项对照 TODO 和盘点记录。每个对象类型、接口和已发现的实质差异都要有证据及处置结果：纳入候选、有依据的无变化或不适用、冲突待核实、缺证据受阻。发现漏项就回到对应代码或契约补查；有证据支持的候选全部纳入。个别项仍受阻时继续交付已核实的候选，并记录缺失证据、影响范围及续办所需条件。

提交后用 [read_knowledge_draft](contracts/read-knowledge-draft.md) 核对服务保存的状态、候选及问题，不绕过页面确认。提交会整份替换唯一待确认草稿，返回替代草稿的 ID。以最近读取的人工修订为合并输入。若遇 10111，提示先处理现有草稿；基准发生变化时重新读取正式版和待确认草稿后再合并。

核对中文时，使用该工具返回的正文。数据库草稿字段若带 `_knowledgePayloadEncoding: "gzip-base64-v1"`，其中 `data` 是压缩后的 Base64 文本，由服务端解压。若回读失败，先核对 `KNOWLEDGE_API_BASE` 是否指向运行知识维护接口的服务。

宣布整理完成前必须校验完整证据链。按对象和接口逐项串起：盘点范围和定位依据 → MCP 存量身份及固定版本（无登记时记录查询结果）→ 已核对的会话、meta、前后端代码或契约及具体位置 → 实质差异或无变化的判断 → 候选操作或无需提交的依据 → 提交后的草稿回读结果（无变更时记录零候选核对结果）。证据需能支持对应结论，标明 FACT、INFERENCE 或 REQUIREMENT。接口证据须覆盖实际调用到后端处理及逐层字段；规则证据须追到实际计算或状态来源。提交后以实际发送的 Change 清单为预期，通过 MCP 按草稿 ID 重新读取知识库中保存的草稿。核对组件身份和基准版本，按 changeId 逐项检查数量、操作、对象 ID、基准及目标版本、完整 content（含嵌套字段）、证据、分组和确认状态，并检查服务返回的问题。仅接受契约明确规定的服务端标识映射或规范化，记录差异及其依据。提交接口返回成功只表明服务已受理，回读一致才可报告草稿保存校验通过。

将实际发送的 MCP 请求参数和 `read_knowledge_draft` 返回的 `content[0].text` 解码后分别保存为 JSON。

通过[大产物入口](contracts/bounded-read.md#大产物校验与提交)提交时，从获批产物中提取该组件的 `request` 作为实际发送内容，从提交结果快照及按草稿 ID 读取的快照中取 `data`。用本地程序直接将这两个 JSON 正文保存到[本轮产物目录](review-checkpoints.md#产物目录)。提交前重新读取基准并与获批基准比对时，也将快照 `data` 交给现有检查脚本。跨上下文续办时，复用该目录中的获批产物和人工修订比较快照，重连后以新快照核对变化。

使用提交响应确认的草稿 ID 设置 `draft_id`，执行回读检查。

```shell
python3 "${skill_root}/script/check_draft_readback.py" \
  --request "${knowledge_dir}/sent-request.json" \
  --readback "${knowledge_dir}/readback.json" --draft-id "${draft_id}"
```

Windows PowerShell 使用下列命令。沿用[准备阶段](review-checkpoints.md#1-生成和校验本地盘点)的占位符填充规则。从获批产物填入 `${approved_coverage_digest}`，复核通过后按审批流程使用 MCP 提交。从提交响应填入 `${draft_id}`，保存请求参数和草稿回读正文后，再执行回读校验。

```powershell
python "${skill_root}/script/check_submission_baseline.py" `
  --plan "${knowledge_dir}\coverage-plan.json" `
  --digest "${approved_coverage_digest}" --component "${component_id}" `
  --context "${knowledge_dir}\fresh-context.json"
```

```powershell
python "${skill_root}/script/check_draft_readback.py" `
  --request "${knowledge_dir}\sent-request.json" `
  --readback "${knowledge_dir}\readback.json" --draft-id "${draft_id}"
```

脚本核对请求身份、草稿状态、正式或首次基准、首次登记 ID 映射和完整候选。输出嵌套字段差异时按上述规则复核。审核链接及用户选择仍需核对；若用 `publish_approved_draft` 发布，须确认令牌绑定的是已获批组件与候选，并在成功后回读 `currentVersionId` 与草稿发布结果。实际变更按回读的选中候选核对；首版返回的页面对象版本可能来自基线。回读中 `confirmationStatus=PENDING` 的条目汇报为已发布、业务口径待确认。

每次处理一个页面或组件子树，逐组件提交和回读，在本次任务内保留实际发送的 Change 清单直至完成回读比对。校验以本次提交后通过草稿查询接口读到的持久化内容为准；发现漏项、多项或字段差异时，列出预期值与实际值并继续核查。

任一应盘点事项缺少证据、候选遗漏、草稿回读未验证或校验有未解决问题时，继续补查和复核。仍无法闭合时汇报已验证成果及具体缺口，状态标为部分完成或受阻。最终汇报引用关键证据位置，使用户可以复核结论。

每次结束都汇报结果，包括无变更和受阻的情况。说明组件、首次基线或增量模式、基准版本、逐类盘点结论、实际提交的变更和服务返回的审核链接及状态。逐项列出未提交的内容及具体原因；还有漏项或未验证项时明确说明未完成。

## 5. 供执行者参考的首次提交示例

假设 meta 及代码核实 `MetricsStrip` 展示有效任务数；MCP 返回 `currentVersionId=null`、`legacyContext.component.id=c1`、只有空身份骨架和 `sourceRevision=r1`。盘点结论：COMPONENT 修改身份骨架；代码中 `status != CANCELLED` 可推断 KNOWLEDGE 指标口径，APPLICABILITY 指向组件数据库 ID `c1`；其余类型逐项记录证据不足或不适用。候选示意：

```json
[
  {"changeId":"c1","operation":"UPDATE","objectType":"COMPONENT","objectId":"c1","baseObjectVersionId":null,"targetVersionId":null,"content":{"componentId":"MetricsStrip","name":"有效任务数","description":"展示按当前筛选条件计算的任务数","details":{"accepts":null,"presents":[{"label":"有效任务数","note":null,"variants":null}],"behaviors":null,"stateFlows":null}},"confirmationStatus":"PENDING","evidence":[{"kind":"FACT","source":"组件源码入口（示意）","excerpt":"展示有效任务数"}],"atomicGroupId":null},
  {"changeId":"c2","operation":"CREATE","objectType":"KNOWLEDGE","objectId":"new:k1","baseObjectVersionId":null,"targetVersionId":null,"content":{"title":"有效任务口径","type":"BUSINESS","kind":"METRIC_RULE","content":"当前实现排除已取消任务。","source":null},"confirmationStatus":"PENDING","evidence":[{"kind":"INFERENCE","source":"任务汇总过滤代码（示意）","excerpt":"status != CANCELLED"}],"atomicGroupId":"g1"},
  {"changeId":"c3","operation":"CREATE","objectType":"APPLICABILITY","objectId":"new:a1","baseObjectVersionId":null,"targetVersionId":null,"content":{"knowledgeId":"new:k1","targetType":"COMPONENT","targetId":"c1","unconditional":true,"condition":null,"exception":null,"replacesKnowledgeId":null},"confirmationStatus":"PENDING","evidence":[{"kind":"FACT","source":"组件取数路径（示意）","excerpt":"指标仅由该组件消费"}],"atomicGroupId":"g1"}
]
```

上述内容为结构示意，不是该项目的真实知识；只有核实目标规则无附加适用条件时才可设 `unconditional=true`。提交时向首次工具传 `r1`、读取时的同一接口列表、这些 changes、新的 `requestId` 和同一份计划签发的 `approvalToken`；发布须用户明确批准，可在详情页或用受控发布工具完成。

## 6. 供执行者参考的更新示例

假设当前版本 `v2` 引用 KNOWLEDGE 对象 `K1` 的明确版本 `kv2`，已有“统计所有任务”；前后端代码可核实排除取消状态，且会话未确认业务目标。盘点其他类型无变化或有明确缺口，针对 `K1` 仅提一条 `UPDATE`：`baseObjectVersionId=kv2`，完整 `content` 保留旧 title/type/kind/source，只将口径改为“当前实现排除取消状态”，证据分别指向代码 FACT 与模型口径归纳 INFERENCE，`confirmationStatus=PENDING`。使用 `submit_knowledge_draft` 工具时 `baseVersionId=v2`，并携带同一计划签发的 `approvalToken`；如果存量口径与当前实现冲突且无法确定应遵循哪个，不写成已确认结论，只报告冲突或提交清楚标识的待确认候选。
