# 结构化检查点

## 1. 生成和校验本地盘点

从[会话组件快照](coverage-bindings.md)的输出中保存 `registrySnapshot` 对象为 `snapshot.json`。从技能目录运行脚本，空库首次整理使用 `--root page`。

```sh
python3 extract_review_clues.py --snapshot snapshot.json --project-root /path/to/frontend \
  --root page --evidence-root /path/to/backend --scratch-topic /path/to/frontend/.scratch/report \
  --prepare > inventory.json
```

只给出存在的相关 `.scratch` 目录。脚本列出涉及项目的 `GLOSSARY.md`，并从每个指定目录读取现有的 `spec.md` 和 `knowledge.md`。读取 `sourceDocuments` 列出的资料。用 `--source` 把已核实的额外实现文件纳入快照。补充来源后重新跑 `--prepare`，合并已填写的盘点结论并复核受影响条目。

在 `inventory.json` 只填写逐组件的盘点项、`review`、`scan` 和 `proposedChanges`，保留脚本生成的范围、原始线索和来源摘要。`scan` 的指标、联动及接口分别填 `checked` 或 `blocked`，并给出查过的位置和结论。提取为空时仍需按实现核实，受阻时在 `scan.item` 填对应受阻盘点键。待正式 ID 或版本的条目用 `blocked` 并写明依赖，在取得依赖之前保留证据及盘点结果。候选引用的 `changeIds` 对应同一组件的 `proposedChanges`。同一共享对象使用一致的临时对象键，并由一个组件提出创建。候选字段可参照[覆盖计划示例](coverage-plan-example.json)的 `request.changes`。

用同一组输入参数把 `--prepare` 换成 `--check-plan inventory.json`。脚本重提取线索，核对来源摘要，验证整页覆盖和候选。校验通过才向标准输出写出候选产物及 `reviewDigest`，失败会返回非零并指出原因。没有服务基准时产物的 `mode` 是 `offline`，用于审查和续办。

服务可用后，仅为本批拟提交的组件读取最新基准。把结果按组件 ID 存入 `contexts.json`，每项包含 `context`（成功读取的正文），首次基线时带 `interfaces`（读取时采用的完整有序清单），唯一待审草稿存在时附 `pending`（完整草稿快照）。按草稿规则先合并仍有效的人工修订。校验命令加 `--contexts contexts.json` 后输出 `mode=submission`，其中 `coveragePlan.components` 已填好提交请求。批准时记录 `reviewDigest`，提交前以同一组参数加 `--approved-digest` 重新运行，再按[草稿流程](draft-workflow.md)核对最新服务基准。正式 ID 或依赖版本补齐后更新原盘点记录并重新校验，保留已有证据。

### 补充结构化线索

从注册表、组件装配、调用点和计算表达式先记录线索，再填写 review。coveragePlan.discovery 使用组件 ID 为键，每个组件下填 metrics、interactions、interfaces 三个字典，键为稳定盘点键，值为来源位置。登记接口键为 direct:接口 ID 或 upstream:接口 ID。新发现接口也使用对应角色键。即使某类无项目也填空字典。用本次核实的快照和目标范围运行只读提取器，整页使用 `--root page`。

```shell
python3 extract_review_clues.py \
  --snapshot snapshot.json --project-root /path/to/frontend --root MetricsStrip \
  --dto direct:search /path/to/SearchRequest.java /path/to/SearchResponse.java
```

将示例中的路径和组件 ID 换成本次已核实的值。`--dto` 可重复传入，每次按「接口键、请求 DTO 路径、响应 DTO 路径」填写。接口键从当前盘点范围的 `requiredItems` 原样复制，保留 `direct:` 或 `upstream:` 前缀。如果报「DTO 对应接口不在提取范围」，先核对本次快照、`--root` 和盘点输出是否一致，再修正参数。

按语言和代码结构选择输入。提取器支持注册表接口、TypeScript 常量字段元组、Java 显式 rate 调用和访问器关联。传 `--rate-source` 指向相关 Java 计算源文件，传 `--page-source` 可追踪 React 本地状态、引用该状态的异步调用和组件属性传递。`--dto` 可提取同目录对象、列表及无前缀的 `@JsonUnwrapped`。接口响应数据默认从 `response.data` 起算，按实际服务确认外层结构。

静态证据不足且结果会影响处置时，使用已有只读观测验证具体链路。运行证据可通过 `--observations runtime-observations.json` 合入线索，每项包含 `key`、`sourceComponent`、`targetComponent`、`triggerEvidence`、`effectEvidence`。观测为空或失败时，将未证实的链路记为缺口。

使用整页本地盘点时，把相同的提取参数传给准备和校验命令。

## 2. 填写盘点结果和提交条件

在 coveragePlan.components 的每个组件内增加 review，与 items、request 同级。review 的 metrics、interactions、interfaces 以线索键索引，可补录取证时新发现的项。每条记录都填 evidence、item（关联 items 的键）和 gap（已核实填 null，有缺口填具体原因和补齐条件）。有缺口的记录关联 blocked 项。如同类还有可提交内容，使用独立的局部受阻项，保留对象类型汇总及候选关联。

- metrics 的 kind 为 derived 或 base。派生指标填 formula 和 dependencies（所引用指标的盘点键列表）。基础指标逐一填写 population、source、filter、window、grouping、deduplication、empty。明确不适用时说明依据。基础口径缺失时填写 gap。派生指标引用受阻口径时不可关联待提交候选。
- interactions 填 direction（inbound 或 outbound）以及 source、action、state、target、response。review.directions 须同时给出 inbound 和 outbound 巡查结论及依据。跨范围来源只取证，是否入稿按已经核实的服务归属及授权范围判定。入稿时 COMPONENT_RELATION.content.interactionId 必须等于同批 INTERACTION 候选的 objectId，不是 changeId。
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
