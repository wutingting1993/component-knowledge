# 结构化检查点

## 产物目录

下文的 `knowledge_dir` 使用 `init_review_workspace.py` 返回的目录绝对路径。

根目录保存总账 `progress.md`、定位输出 `registry.json`、取证队列、`inventory.json`、`contexts.json`、`submission.json` 和本轮校验结果。新会话从[总账](../SKILL.md#更新待办)开始续办。子代理交接文件写入 `tasks/`。本轮使用的 MCP 快照按原 JSON 文件复制到 `mcp/`，保留工具返回的文件名。后续校验用这份本地副本，MCP 有界续读仍使用工具返回的 `snapshotId`。提交大产物时，由本轮的 `submission.json` 原样复制到 MCP 返回的 `submissionPath`。

## 1. 生成和校验本地盘点

用[会话组件快照](coverage-bindings.md)保存完整 `registry.json`，将同一文件传给盘点脚本。`--frontend-root` 是构建快照时使用的前端根目录，旧命令中的 `--project-root` 仍可用。`--evidence-root` 是存放资料或后端实现的项目根，可重复指定。若快照使用旧路由值，先按已核实的实体入口重新生成快照，并按[页面登记规则](coverage-bindings.md#页面登记)处理旧记录。

示例中的 `${xxx}` 由模型在执行前替换为已核实的实际值。用已加载的技能目录填 `${skill_root}`，用项目资料所在的仓库根填 `${repo_root}`，用实际前端根填 `${frontend_root}`。页面名和组件标识取自本轮范围。命令交给 shell 前应完成全部替换，并保留路径参数的正确引用。

新任务先在项目仓库根运行初始化命令。读取脚本输出的绝对路径，用它填充后续命令中的 `${knowledge_dir}`。续办使用原产物目录。

```sh
python3 "${skill_root}/script/init_review_workspace.py"
```

初始化成功后运行定位和盘点。整页盘点时省略 `--component-id` 并使用 `--root page`。

```sh
python3 "${skill_root}/script/build_registry_snapshot.py" \
  "${frontend_root}" "${page_name}" --component-id "${component_id}" \
  --output "${knowledge_dir}/registry.json"

python3 "${skill_root}/script/extract_review_clues.py" \
  --snapshot "${knowledge_dir}/registry.json" --frontend-root "${frontend_root}" \
  --root "${component_id}" --evidence-root "${repo_root}" \
  --prepare --output "${knowledge_dir}/inventory.json"
```

只盘点筛选栏时使用 `--root FilterBar`。例如模板中有 `INTERFACE` 和 `direct:GET__api_tech-ops_filters`，两个键都要保留。若同一条接口候选覆盖两项，两项可以引用同一个 `changeId`，候选清单只写一次。接口字段路径用纯文本。对 DTO 对象数组，按源码证据继续盘点元素字段，并在接口候选的字段树中填写对应的 `children`。

准备成功时回显搜索根和命中的资料。脚本查找 `GLOSSARY.md`，以及 `.scratch` 下的 `spec.md` 和 `knowledge.md`。`sourceDocuments` 包含词汇表及与页面同名的主题资料。其余候选按主题目录去重，从 `sourceDocumentCandidates` 核实后用 `--scratch-topic` 传主题目录名或已核实的目录。查找跳过 `.scratch` 下的 `issues/`。用 `--source` 补充实现文件。首轮已核实的来源可直接传给准备命令；之后补充来源时，输出至同一轮的新盘点文件，合并已核实结论后再校验。

在 `inventory.json` 填写逐组件的盘点项、`review`、`scan` 和候选。候选优先使用下文的 `findings`，也可填写 `proposedChanges`，保留脚本生成的范围、原始线索和来源摘要。`scan` 的指标、联动及接口分别填 `checked` 或 `blocked`，并给出查过的位置和结论。模型自动核对空结果，不将提取为空视为已证实无内容。显式传入的 DTO 按方向查看 `discovery.dtoSources`，自动阅读类型、嵌套源码和序列化配置，再填写接口 `dtoReview.request` 或 `dtoReview.response` 的 `status: checked` 和 `evidence`。补录漏出的字段；确认某方向没有字段时在该方向填 `noFieldsEvidence`，说明实际响应或请求契约。回调线索按 `discovery.callbackCandidates` 的键填写 `review.callbackReview`，状态和证据记录实际回调、状态写入及是否有消费者。有证据支持动作但没有下游消费者时只整理交互。证据不足时填 `status: blocked`、已查位置和具体 `gap`，同步处置对应盘点项。若续办的旧盘点缺少新线索，重新准备并合并已核实结论。待正式 ID 或版本的条目用 `blocked` 并写明依赖，在取得依赖之前保留证据及盘点结果。候选引用的 `changeIds` 对应同一组件的 `proposedChanges`。同一共享对象使用一致的临时对象键，并由一个组件提出创建。候选字段可参照[覆盖计划示例](coverage-plan-example.json)的 `request.changes`。

用同一组输入参数把 `--prepare` 换成 `--check-plan inventory.json`。脚本重提取线索，核对来源摘要，验证指定范围的覆盖和候选。传 `--output` 时脚本生成 UTF-8 JSON，并回显路径和 `reviewDigest`。本轮校验失败且无组件可继续时返回非零，旧产物不可用于本轮。保持原标准输出模式的调用可省略 `--output`。没有服务基准时产物的 `mode` 是 `offline`，用于审查和续办。

服务可用后，为本批拟提交的组件读取最新基准。把结果按组件 ID 存入 `contexts.json`，每项包含 `context`（成功读取的正文），首次基线时带 `interfaces`（读取时采用的完整有序清单），唯一待审草稿存在时附 `pending`（完整草稿快照）。校验命令加 `--contexts contexts.json` 后，脚本保留旧草稿中的有效候选。基准缺失、草稿冲突等原因进入 `submissionBlocked`。只有 `submissionReady` 的组件会生成请求，原始盘点和受阻条目的证据继续保留。批准时记录 `reviewDigest`，提交前以同一组参数加 `--approved-digest` 重跑，再按[草稿流程](draft-workflow.md)核对最新基准。

使用[有界快照](contracts/bounded-read.md)时，按下文归档原始副本并生成 `contexts.json`。本地校验核对页面、组件、草稿身份和任务标识，并从快照请求参数取得有序接口清单。提交默认使用[大产物校验与提交](contracts/bounded-read.md#大产物校验与提交)。

以下命令与准备阶段使用相同的范围和取证参数。若准备时用了 `--source`、`--dto` 或 `--response-dto`，也在这里原样保留。

```sh
python3 "${skill_root}/script/extract_review_clues.py" \
  --snapshot "${knowledge_dir}/registry.json" --frontend-root "${frontend_root}" \
  --root "${component_id}" --evidence-root "${repo_root}" \
  --check-plan "${knowledge_dir}/inventory.json" \
  --contexts "${knowledge_dir}/contexts.json" --output "${knowledge_dir}/submission.json"
```

Windows 从项目仓库根在 PowerShell 中运行。当前位于 `cmd.exe` 时，先运行以下命令进入 PowerShell。

```cmd
powershell -NoProfile
```

```powershell
python "${skill_root}/script/init_review_workspace.py"
```

从输出填入 `${knowledge_dir}` 后，按顺序执行定位和盘点。上一条命令成功后继续。

```powershell
python "${skill_root}/script/build_registry_snapshot.py" "${frontend_root}" "${page_name}" `
  --component-id "${component_id}" --output "${knowledge_dir}/registry.json"

python "${skill_root}/script/extract_review_clues.py" `
  --snapshot "${knowledge_dir}/registry.json" --frontend-root "${frontend_root}" `
  --root "${component_id}" --evidence-root "${repo_root}" `
  --prepare --output "${knowledge_dir}/inventory.json"
```

完成盘点并保存 `contexts.json` 后执行。

```powershell
python "${skill_root}/script/extract_review_clues.py" `
  --snapshot "${knowledge_dir}/registry.json" --frontend-root "${frontend_root}" `
  --root "${component_id}" --evidence-root "${repo_root}" `
  --check-plan "${knowledge_dir}/inventory.json" `
  --contexts "${knowledge_dir}/contexts.json" --output "${knowledge_dir}/submission.json"
```

需要临时取证脚本时将它保存在本轮目录。保留本轮证据和辅助文件即可交付。

单个组件的盘点或基准校验失败时，在产物中查看对应阻塞原因。修复原 `inventory.json` 或基准文件后重跑，其他已通过的组件可以继续审批。整页范围不一致、取证来源变化或尚未消解的共享对象冲突仍须先修复。

### 归档 MCP 快照

取得成功的有界响应后，立即将工具返回的 JSON 或解码后的快照描述保存为本轮的独立 UTF-8 JSON 文件。描述需包含 `snapshotId`、`artifactPath` 及响应提供的 `submissionPath`。提交和回读也分别留档。下面的命令需要本轮的 `registry.json`；`${mcp_response_path}` 由模型填入刚保存的响应文件路径。逐条归档，已保存多条响应时也可重复传入 `--response`，按取得顺序处理。

```sh
python3 "${skill_root}/script/archive_review_snapshots.py" \
  --knowledge-dir "${knowledge_dir}" \
  --response "${mcp_response_path}"
```

```powershell
python "${skill_root}/script/archive_review_snapshots.py" `
  --knowledge-dir "${knowledge_dir}" `
  --response "${mcp_response_path}"
```

脚本从批量登记结果的 `data.baselines` 归档各组件基准，或从单次读取归档组件基准和待审草稿。它将完整快照保存到 `mcp/`，在 `mcp/index.json` 记录快照定位，并生成 `contexts.json`。唯一待审草稿归档后按其 ID 配对。输出的 `warnings` 按组件提示尚缺的待审草稿，或首次基线漏传的有序接口数组。确认无接口时用 `[]` 重读；接口未知时继续取证。直接运行脚本归档，无需把基准和草稿正文展开到模型上下文。桥接与脚本需要能访问响应中的快照路径；若本轮尚无归档且路径已失效，按原接口顺序重新读取基准及适用的待审草稿。

上下文压缩后，从 `progress.md`、`mcp/index.json` 和现有盘点记录确认进度。必要时从已归档快照重建 `contexts.json`。由主 Agent 顺序执行归档及重建。

```sh
python3 "${skill_root}/script/archive_review_snapshots.py" \
  --knowledge-dir "${knowledge_dir}"
```

```powershell
python "${skill_root}/script/archive_review_snapshots.py" `
  --knowledge-dir "${knowledge_dir}"
```

下面是按组件 ID 索引的有界格式。路径相对于 `contexts.json`。已通过旧工具取得的内联基准仍使用 `context`、`interfaces`、`pending` 约定，同一组件填写一种格式。

```json
{
  "ScopeBar": {
    "contextSnapshot": "mcp/0123456789abcdef0123456789abcdef.json"
  },
  "FilterBar": {
    "contextSnapshot": "mcp/11111111111111111111111111111111.json",
    "pendingSnapshot": "mcp/22222222222222222222222222222222.json"
  }
}
```

本地副本用于取证和复核。MCP 进程重连后，在线提交重新读取基准，使用新响应返回的 `snapshotId` 和 `submissionPath`，并按草稿流程核对已获批基准是否变化。

### 简化填写

填写组件行的 `findings`。键是准备阶段列出的盘点键，值为本次业务判定。使用简化填写的盘点项保留原模板的空状态，由脚本补齐 `items`、候选 ID 和证据关联。

```json
{
  "findings": {
    "COMPONENT": {
      "disposition": "candidate",
      "behavior": "筛选条件改变后重新查询，并刷新需关注支行卡片。",
      "difference": "已发布说明只记录了条件变更。",
      "evidence": {"kind": "FACT", "source": "页面源码:409", "excerpt": "queryAttentionBranches(filters)"}
    }
  }
}
```

组件说明候选可以省略 `change`。离线时先生成待核实服务状态的预览。在线时脚本根据基准生成首次候选或复用说明一致的首次待审候选。已登记且无待审草稿时，使用现有数据库 ID 更新说明并保留已核实的其他字段；已有正式版本时同样只更新说明。说明一致时跳过该候选。其他对象的候选通过 `change` 填写操作、对象身份和所需正文。现有详细填写方式仍可使用。

盘点处置值沿用 `candidate`、`unchanged`、`inapplicable` 和 `blocked`。受阻用 `gap` 写明原因及补齐条件。联动入站和出站结论可写在 `findings.INTERACTION.directions`。已发现的指标口径、双向联动或 DTO 字段仍须填写对应证据，脚本会继续检查。

逐接口的候选在 `findings[接口键].change.content` 填写一次完整字段树。字段复核仍填写 `codeCheck` 和缺口。路径唯一匹配时脚本将正文里的 `type`、`required`、`nullable`、`meaning` 补入复核。复核键按 `request.<path>`、`request.<location>.<path>` 或 `response.data.<path>` 填写。路径有歧义时带输入位置。更新候选沿用已登记字段 ID 和已核实的人工修订。

保留原始 `discovery.interfaceFields` 和生成的字段路径记录。已提取但经序列化核实为误报的路径，在对应 `review.interfaces[接口键].fields[路径].codeCheck` 填 `excluded`、源码位置和排除依据，候选正文省略该路径。人工补齐的真实路径在同一 `fields` 中增加条目，填 `added` 和源码依据，并纳入适用的候选字段树。尚未核实的字段填 `unresolved` 并将具体缺口汇总到接口；某方向仍缺证据时将对应 `dtoReview` 标为 `blocked`。对象数组分别核对容器与元素字段。

### 候选正文

按实际情况从下面的字段形状起步。引用值使用已核实的对象 ID 或当前变更允许的临时键。

| 对象 | 填写示例 |
|---|---|
| KNOWLEDGE | `{"title":"筛选口径","type":"BUSINESS","kind":"BUSINESS_RULE","content":"按已确认的条件筛选"}` |
| APPLICABILITY | `{"knowledgeId":"new:filter-rule","targetType":"COMPONENT","targetId":"组件数据库ID","unconditional":true}` |
| INTERFACE 的 `examples[]` | `{"id":"filter-result","name":"默认查询","description":"查询成功","request":"{}","response":"{\"data\":[]}"}` |

知识类型还支持 `TECHNICAL`，种类还支持 `METRIC_RULE`、`TECHNICAL_RULE`、`CONFLICT`。接口正文仍须包含完整字段树及其他必填项，参照[接口候选示例](contracts/common-schema.md#更新接口候选示例)。本地和 MCP 都会预检上表涉及的正文，后端继续执行完整契约校验。

### 续办已核实的候选

联动已经由源码证实、只缺正式 ID 时，保留 `review` 的已核实状态和完整联动链路，将 `gap` 留为 `null`。在关联盘点项的 `status` 填 `blocked`，在 `waitFor` 列出依赖。组件 ID 依赖使用页面内组件标识。共享对象已有可核实的正式对象 ID、当前仍需等版本时，记录对象类型、对象 ID 和持有该对象的组件。

```json
{
  "status": "blocked",
  "evidence": "筛选回调和卡片刷新已由源码核实，等待两端组件登记",
  "changeIds": [],
  "waitFor": [
    {"kind": "component_id", "componentId": "FiltersBar"},
    {"kind": "component_id", "componentId": "BranchWatch"}
  ]
}
```

共享版本项示例为 `{"kind":"object_version","componentId":"FiltersBar","objectType":"KNOWLEDGE","objectId":"rule-id"}`。上述组件须存在于当前页面快照。立项时还没有正式共享对象 ID，可先在受阻项写明依赖，拿到正式 ID 后再补结构化条件。

登记后将依赖组件的最新读取结果也放进 `contexts.json`，即使该组件本轮没有候选。重跑同一条本地校验命令。输出的 `deferred` 会列出 `waiting` 及缺少的条件，或 `ready_to_review` 及已核实的 ID、版本。可续办的条目仍保留受阻状态，待模型复核 ID、复用证据构建候选并移除 `waitFor` 后，重新校验和审批。脚本从组件当前正式清单核对共享对象版本。

### 补充结构化线索

从注册表、组件装配、调用点和计算表达式先记录线索，再填写 review。coveragePlan.discovery 使用组件 ID 为键，每个组件下填 metrics、interactions、interfaces 三个字典，键为稳定盘点键，值为来源位置。登记接口键为 direct:接口 ID 或 upstream:接口 ID。新发现接口也使用对应角色键。即使某类无项目也填空字典。用本次核实的快照和目标范围运行只读提取器，整页使用 `--root page`。

```sh
python3 "${skill_root}/script/extract_review_clues.py" \
  --snapshot "${knowledge_dir}/registry.json" --frontend-root "${frontend_root}" \
  --root "${component_id}" --evidence-root "${repo_root}" \
  --dto direct:search SearchRequest.java SearchResponse.java \
  --prepare --output "${knowledge_dir}/inventory-dto.json"
```

Controller 已证实接口只有响应 DTO 时，可以同时传入已核实的资料主题。使用本轮真实接口键及路径，仍从实际 Controller 与前端请求核对请求契约。

```sh
python3 "${skill_root}/script/extract_review_clues.py" \
  --snapshot "${knowledge_dir}/registry.json" --frontend-root "${frontend_root}" \
  --root "${component_id}" --evidence-root "${repo_root}" \
  --scratch-topic "${repo_root}/.scratch/TechOpsAnalysis" \
  --response-dto direct:GET__api_tech-ops_filters FilterMetadataResponse.java \
  --prepare --output "${knowledge_dir}/inventory-dto.json"
```

`--dto` 可重复传入，每次按「接口键、请求 DTO 文件、响应 DTO 文件」填写。脚本在前端及 `--evidence-root` 指定的项目内按文件名查找。出现同名候选时，根据 Controller 或 Java `import` 核实，再传入具体路径。接口键从当前盘点范围的 `requiredItems` 原样复制，保留角色前缀。

`--rate-source` 和 `--page-source` 同样接受文件名或已核实的路径。提取器可追踪 React 本地状态、TypeScript 指标字段和 Java 显式 rate 调用。DTO 嵌套类型按同目录或显式 Java `import` 查找，接口响应结构按实际服务核实。

静态证据不足且结果会影响处置时，使用已有只读观测验证具体链路。运行证据可通过 `--observations "${knowledge_dir}/runtime-observations.json"` 合入线索，每项包含 `key`、`sourceComponent`、`targetComponent`、`triggerEvidence`、`effectEvidence`。观测为空或失败时，将未证实的链路记为缺口。

使用整页本地盘点时，把相同的提取参数传给准备和校验命令。

## 2. 填写盘点结果和提交条件

在 coveragePlan.components 的每个组件内增加 review，与 items、request 同级。review 的 metrics、interactions、interfaces 以线索键索引，可补录取证时新发现的项。每条记录都填 evidence、item（关联 items 的键）和 gap（已核实填 null，有缺口填具体原因和补齐条件）。有缺口的记录关联 blocked 项。如同类还有可提交内容，使用独立的局部受阻项，保留对象类型汇总及候选关联。

- metrics 的 kind 为 derived 或 base。派生指标填 formula 和 dependencies（所引用指标的盘点键列表）。基础指标逐一填写 population、source、filter、window、grouping、deduplication、empty。明确不适用时说明依据。类别或基础口径缺证据时填写 gap，未核实的类别可以留空。派生指标引用受阻口径时不可关联待提交候选。
- interactions 填 direction（inbound 或 outbound）以及 source、action、state、target、response。方向尚未核实的受阻条目可填写 gap 并将 direction 留空。review.directions 须同时给出 inbound 和 outbound 巡查结论及依据。跨范围来源只取证，是否入稿按已经核实的服务归属及授权范围判定。入稿时 COMPONENT_RELATION.content.interactionId 必须等于同批 INTERACTION 候选的 objectId。
- interfaces 的 item 与线索键一致。提取结果中的 interfaceFields 保留在 discovery，覆盖校验会与 fields 对照。identifiedFields 为实现中识别的请求及响应字段路径列表，fields 以同一路径为键存储 type、required、nullable、meaning，或具体 gap。路径应区分请求与响应并标记数组层级。未登记不影响梳理。无字段时交代 noFieldsEvidence，无法取得字段时说明 gap。校验、错误及示例依据取证规则记录在盘点及候选正文。

## 3. 对照脚本线索和代码

对照直接相关的实现核实脚本线索，补录漏项。同一实现的 DTO 字段清单和已核实证据可在组件间复用，逐组件确认用途和差异。每笔指标、联动、接口和接口字段记录都附 `codeCheck`，包含 `status`、`source`（已核实的代码位置）和 `finding`（代码证明了什么，或仍缺什么）。

| 状态 | 用法 |
| --- | --- |
| confirmed | 提取线索已由实际代码证实 |
| corrected | 线索存在，但以代码核实的条件、公式、路径或方向修正；finding 说明差异 |
| excluded | 代码证明提取误报；保留线索和排除依据，指标、联动或接口关联 inapplicable，字段不进入接口候选 |
| added | 脚本未提取但源码已证实；直接添加到 review，完整填写口径、联动链或字段 |
| unresolved | 已读源码且可用证据仍不足；填写 gap，进入评审缺口 |

保留原提取清单；用 review 记录纠正和代码补充。字段是否由提取器发现以 discovery.interfaceFields 为准。校验器检查每条记录都有对照结论及证据位置；评审核对证据是否支持结论。已有简式计划仍兼容，结构化计划按本节执行。

## 4. 校验、审批与回读

先运行覆盖校验，再按取证与草稿流程核对内容。脚本检查线索是否处置、公式依赖是否齐全且无环、双向联动是否有结论、已识别字段是否盘点，本批是否重复新增同方法和同地址的接口、是否由多个组件修改同一正式共享对象，以及引用是否提供正式版本 ID。工具只检查记录和已声明的依赖，仍需对照实现核对公式正文、字段发现和证据。保留已核实内容和独立候选；共享对象归属、字段 ID 和跨草稿引用按服务已确认契约核对。提交与回读仍执行草稿流程。
