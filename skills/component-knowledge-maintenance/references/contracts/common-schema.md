# 通用契约定义

本页定义组件知识 MCP 工具复用的数据结构。工具入口见 [工具清单](knowledge-ingestion.md#工具清单)。字段表的「必填」指键是否必须出现，「可空」指键出现时可否取 JSON `null`。数组按定义传入，只有证实没有条目时才用 `[]` 表示已知为空。

## MCP 响应信封

JSON-RPC 的参数或会话错误可以出现在协议 error 中。工具成功后先解码 text，再按工具文档读取业务字段。业务错误码目前出现在错误文字中。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `isError` | 布尔值 | 工具正常返回时是 | 否 | false 表示调用成功，true 表示工具错误。 |
| `content` | TextContent[] | 工具正常返回时是 | 否 | 当前桥接层返回一个文本项。 |
| `content[0].type` | 字符串 | 是 | 否 | 固定为 text。 |
| `content[0].text` | 字符串 | 是 | 否 | 成功时为可解码的 JSON 文本，失败时为错误文字。 |

## Result 信封

此结构用于 HTTP 后端。业务失败通常通过 HTTP 200 的 Result 表达。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `code` | 整数 | 是 | 否 | HTTP 后端业务码，成功为 200。 |
| `success` | 布尔值 | 是 | 否 | 后端业务成功标识。 |
| `message` | 字符串 | 是 | 否 | 后端业务消息。 |
| `data` | 对象、数组或 null | 是 | 是 | 后端正文，桥接层将成功正文转为 MCP 文本。 |

## 身份与命名

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `systemCode` | 非空字符串 | 是 | 否 | 来自页面身份快照。 |
| `projectCode` | 非空字符串 | 是 | 否 | 来自同一页面身份快照。 |
| `pagePath` | 非空字符串 | 是 | 否 | 实体页面入口相对前端根目录的路径。 |
| `componentId` | 非空字符串 | 组件级请求是 | 否 | 登记在页面里的组件标识。 |
| `COMPONENT.content.componentId` | 非空字符串 | 提交 COMPONENT 正文时是 | 否 | 与组件请求的页面内标识一致。 |
| `INTERACTION.content.componentId` | 非空字符串 | 是 | 否 | 交互归属组件的正式数据库 ID。 |
| `COMPONENT_RELATION.content.interactionId` | 非空字符串 | 是 | 否 | 源交互的对象 ID。同批创建时使用 INTERACTION 候选的临时 objectId。 |
| `COMPONENT_RELATION.content.targetComponentId` | 非空字符串 | 是 | 否 | 目标组件的数据库 ID。首次登记的临时引用见基线契约。 |

## 接口定位项

首次基线提交使用基准读取时同内容、同顺序的 interfaces 数组。已明确无接口时传 []。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `method` | 非空字符串 | 是 | 否 | 已核实的 HTTP 方法。 |
| `address` | 非空字符串 | 是 | 否 | 知识服务的接口地址标识。 |

## 分页

此表用于对象搜索、对象历史、待审草稿和组件版本等采用该结构的结果。请求默认值由具体工具说明。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `items` | 数组 | 是 | 否 | 该页结果，条目类型由具体工具定义。 |
| `offset` | 非负整数 | 是 | 否 | 本页起始偏移。 |
| `limit` | 正整数 | 是 | 否 | 本页大小。 |
| `total` | 非负整数 | 待审草稿列表返回 | 否 | 范围内结果总数。 |
| `hasMore` | 布尔值 | 是 | 否 | 是否还有后续页。 |

## 组件版本

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `id` | 字符串 | 是 | 否 | 组件版本 ID。 |
| `componentId` | 字符串 | 是 | 否 | 组件数据库 ID。 |
| `versionNo` | 整数 | 是 | 否 | 组件版本号。 |
| `previousVersionId` | 字符串或 null | 是 | 是 | 上一组件版本 ID。 |
| `draftId` | 字符串 | 是 | 否 | 来源草稿 ID。 |
| `summary` | 字符串或 null | 是 | 是 | 该版本说明。 |
| `current` | 布尔值 | 是 | 否 | 是否为当前生效版本。 |
| `restoredFromVersionId` | 字符串或 null | 是 | 是 | 恢复来源版本 ID。 |
| `restoredFromVersionNo` | 整数或 null | 存在恢复来源时返回 | 是 | 恢复来源的可读版本号。 |
| `createdAt` | 字符串 | 是 | 否 | 版本创建时间。 |

## ManifestEntry

同一清单中的对象身份唯一。引用须属于同系统、同项目，并可解析到指定版本。清单顺序用于展示。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `objectType` | 对象类型枚举 | 是 | 否 | 该引用的对象类型。 |
| `objectId` | 非空字符串 | 是 | 否 | 稳定对象 ID。 |
| `versionId` | 非空字符串 | 是 | 否 | 清单绑定的固定对象版本 ID。 |

## ObjectVersion

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `id` | 字符串 | 是 | 否 | 对象版本 ID。 |
| `systemCode` | 字符串 | 是 | 否 | 所属系统。 |
| `projectCode` | 字符串 | 是 | 否 | 所属项目。 |
| `objectType` | 对象类型枚举 | 是 | 否 | 决定 content 使用哪个正文类型。 |
| `objectId` | 字符串 | 是 | 否 | 跨版本稳定的对象 ID。 |
| `versionNo` | 整数 | 是 | 否 | 对象版本序号。 |
| `previousVersionId` | 字符串或 null | 是 | 是 | 上一对象版本 ID。 |
| `schemaVersion` | 整数 | 是 | 否 | 当前正文版本为 1。 |
| `versionPurpose` | 枚举 | 是 | 否 | NORMAL 或 BASELINE。 |
| `lifecycleState` | 枚举 | 是 | 否 | ACTIVE 或 EXPIRED。 |
| `confirmationStatus` | 枚举或 null | 是 | 是 | CONFIRMED 或 PENDING。 |
| `content` | 对象 | 是 | 否 | 按 objectType 选择下方正文结构。 |
| `evidence` | Evidence[] | 是 | 否 | 版本证据。 |
| `draftId` | 字符串或 null | 是 | 是 | 来源草稿。 |
| `createdAt` | 字符串 | 是 | 否 | 对象版本创建时间。 |

## content 类型

CREATE 和 UPDATE 的 content 按 objectType 选择完整正文。候选更新应保留已核实且未修改的字段与稳定 ID。各类正文详见下表。对象引用按目标的稳定 ID 和具体绑定规则填写。

## COMPONENT

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `componentId` | 非空字符串 | 提交正文时是 | 否 | 页面内组件标识。 |
| `name` | 字符串或 null | 是 | 是 | 组件名称。允许空字符串。 |
| `description` | 字符串或 null | 是 | 是 | 组件职责说明。允许空字符串。 |
| `details` | ComponentDetails | 是 | 否 | 组件详情。 |

## ComponentDetails

null 表示未登记。已有依据确认没有条目时使用 []。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `accepts` | ComponentInput[] 或 null | 是 | 是 | 可接收的内容。 |
| `presents` | ComponentPresentation[] 或 null | 是 | 是 | 可展示的内容。 |
| `behaviors` | 字符串数组或 null | 是 | 是 | 组件行为。 |
| `stateFlows` | ComponentStateFlow[] 或 null | 是 | 是 | 状态链。 |

## ComponentInput

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `label` | 非空字符串 | 是 | 否 | 输入名称。 |
| `detail` | 字符串或 null | 否 | 是 | 输入补充说明。 |

## ComponentPresentation

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `label` | 非空字符串 | 是 | 否 | 展示项名称。 |
| `note` | 字符串或 null | 否 | 是 | 展示说明。 |
| `variants` | 字符串数组或 null | 否 | 是 | 展示变体。 |

## ComponentStateFlow

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `label` | 字符串 | 是 | 否 | 状态链名称。 |
| `managedBy` | 字符串 | 是 | 否 | 管理状态的主体。 |
| `input` | 字符串 | 是 | 否 | 进入状态链的输入。 |
| `update` | 字符串 | 是 | 否 | 如何更新状态。 |
| `impact` | 字符串 | 是 | 否 | 状态变化的实际影响。 |

## PAGE 与 FLOW

PAGE 和 FLOW 各自使用此结构。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `name` | 字符串或 null | 是 | 是 | 页面或流程名称。允许空字符串。 |
| `description` | 字符串或 null | 是 | 是 | 页面或流程用途。允许空字符串。 |

## KNOWLEDGE

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `title` | 非空字符串 | 是 | 否 | 知识标题。 |
| `type` | 枚举 | 是 | 否 | BUSINESS 或 TECHNICAL。 |
| `kind` | 枚举 | 是 | 否 | BUSINESS_RULE、METRIC_RULE、TECHNICAL_RULE 或 CONFLICT。 |
| `content` | 非空字符串 | 是 | 否 | 可复核的知识正文。 |
| `source` | 字符串或 null | 否 | 是 | 业务来源。候选证据另写在 evidence 中。 |

## INTERFACE

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `method` | 非空字符串 | 是 | 否 | 实际 HTTP 方法。 |
| `path` | 非空字符串 | 是 | 否 | 实际 HTTP 路径。 |
| `address` | 非空字符串 | 是 | 否 | 知识服务采用的接口地址标识。 |
| `serviceCode` | 非空字符串 | 是 | 否 | 接口所属服务编码。 |
| `name` | 字符串或 null | 否 | 是 | 接口名称。 |
| `description` | 字符串或 null | 否 | 是 | 接口业务用途。 |
| `requestType` | 字符串或 null | 否 | 是 | 已核实的请求类型。 |
| `responseType` | 字符串或 null | 否 | 是 | 已核实的响应类型。 |
| `inputs` | InputGroup[] | 是 | 否 | 按位置分组的输入字段。 |
| `outputs` | InterfaceField[] | 是 | 否 | 响应字段树。 |
| `errors` | InterfaceError[] | 是 | 否 | 错误定义。 |
| `examples` | InterfaceExample[] | 是 | 否 | 请求响应示例。 |
| `ruleIds` | 字符串数组 | 是 | 否 | 每项为非空规则对象稳定 ID。 |

## InputGroup

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `location` | 非空字符串 | 是 | 否 | 输入参数位置。 |
| `fields` | InterfaceField[] | 是 | 否 | 该位置下的字段。 |

## InterfaceField

required 或 nullable 缺证据时先查可保留的旧值。仍无法确认时暂停该接口候选。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `id` | 非空字符串 | 是 | 否 | 字段稳定 ID，更新时保留已登记值。 |
| `name` | 非空字符串 | 是 | 否 | 真实报文中的字段名。 |
| `path` | 非空字符串 | 是 | 否 | 完整字段路径，例如 tasks[].taskId。 |
| `type` | 非空字符串 | 是 | 否 | 经类型定义和序列化核实的字段类型。 |
| `location` | 非空字符串 | 是 | 否 | 字段实际所在位置。 |
| `required` | 布尔值 | 是 | 否 | 报文是否必须出现该字段。 |
| `nullable` | 布尔值 | 是 | 否 | 该字段出现时是否可以取 null。 |
| `meaning` | 字符串或 null | 否 | 是 | 字段业务含义。 |
| `detail` | 字符串或 null | 否 | 是 | 字段补充说明。 |
| `validation` | 字符串或 null | 否 | 是 | 已核实的字段约束。 |
| `children` | InterfaceField[] | 是 | 否 | 递归子字段。叶子填 []。 |

## InterfaceError

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `id` | 非空字符串 | 是 | 否 | 错误定义稳定 ID。 |
| `code` | 非空字符串 | 是 | 否 | 该接口实际返回的业务错误码。 |
| `description` | 非空字符串 | 是 | 否 | 错误的业务含义。 |
| `triggerCondition` | 非空字符串 | 是 | 否 | 实际触发条件。 |
| `httpStatus` | 整数 | 是 | 否 | 错误对应的 HTTP 状态码。 |

## InterfaceExample

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `id` | 非空字符串 | 是 | 否 | 示例稳定 ID。 |
| `name` | 非空字符串 | 是 | 否 | 示例场景名称。 |
| `description` | 字符串 | 是 | 否 | 示例覆盖的行为说明。 |
| `request` | 可解析为 JSON 的非空字符串 | 是 | 否 | 已核实的请求样例。 |
| `response` | 可解析为 JSON 的非空字符串 | 是 | 否 | 已核实的响应样例。 |

## APPLICABILITY

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `knowledgeId` | 非空字符串 | 是 | 否 | 知识对象稳定 ID。 |
| `targetType` | 枚举 | 是 | 否 | COMPONENT、PAGE、FLOW 或 INTERFACE。 |
| `targetId` | 非空字符串 | 是 | 否 | 被应用对象的稳定 ID。 |
| `unconditional` | 布尔值 | 是 | 否 | 确认无适用条件时才填 true。 |
| `condition` | 字符串或 null | 否 | 是 | 适用条件。 |
| `exception` | 字符串或 null | 否 | 是 | 例外条件。 |
| `replacesKnowledgeId` | 字符串或 null | 否 | 是 | 明确被替代的知识对象 ID。 |

## PAGE_FLOW

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `pageId` | 非空字符串 | 是 | 否 | 页面对象稳定 ID。 |
| `flowId` | 非空字符串 | 是 | 否 | 流程对象稳定 ID。 |

## INTERACTION

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `componentId` | 非空字符串 | 是 | 否 | 归属组件数据库 ID。 |
| `action` | 非空字符串 | 是 | 否 | 已核实的动作。 |
| `triggerCondition` | 字符串或 null | 否 | 是 | 实际触发条件。 |
| `providedContent` | 字符串或 null | 否 | 是 | 交互向其他组件提供的内容。 |
| `response` | 字符串或 null | 否 | 是 | 源组件对自己发出动作的响应。 |
| `sortOrder` | 整数或 null | 否 | 是 | 展示顺序。 |

## COMPONENT_RELATION

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `interactionId` | 非空字符串 | 是 | 否 | 源交互对象 ID。 |
| `targetComponentId` | 非空字符串 | 是 | 否 | 目标组件数据库 ID，须不同于源组件。 |
| `effect` | 非空字符串 | 是 | 否 | 目标组件实际受到的影响。 |
| `condition` | 字符串或 null | 否 | 是 | 联动触发的条件。 |
| `sortOrder` | 整数或 null | 否 | 是 | 展示顺序。 |

## Evidence

交互与联动候选需要非空证据。经本技能生成的候选均需有证据。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `kind` | 枚举 | 是 | 否 | FACT、REQUIREMENT 或 INFERENCE。 |
| `source` | 非空字符串 | 是 | 否 | 可定位的源码、契约或用户需求来源。 |
| `excerpt` | 非空字符串 | 是 | 否 | 该来源支持的具体事实、要求或推导。 |

## Change

UNLINK 解除当前组件引用。EXPIRE 形成停用对象版本。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `changeId` | 非空字符串 | 是 | 否 | 草稿内唯一。相同候选重试时沿用。 |
| `operation` | 枚举 | 是 | 否 | CREATE、UPDATE、LINK、UNLINK、UPGRADE_REFERENCE 或 EXPIRE。 |
| `objectType` | 对象类型枚举 | 是 | 否 | 决定 content 的正文类型。 |
| `objectId` | 非空字符串 | 是 | 否 | CREATE 使用 new: 前缀临时键；其余使用已核实的稳定 ID。 |
| `baseObjectVersionId` | 字符串或 null | 是 | 是 | 正式版 UPDATE 和 EXPIRE 使用非空对象版本 ID；基线候选可以为空。 |
| `targetVersionId` | 字符串或 null | 是 | 是 | LINK 和 UPGRADE_REFERENCE 使用正式对象版本 ID。 |
| `content` | 对象或 null | 是 | 是 | CREATE 和 UPDATE 使用对应类型的完整正文。 |
| `confirmationStatus` | 枚举或 null | 是 | 是 | CONFIRMED 或 PENDING。推断标记 PENDING。 |
| `evidence` | Evidence[] | 是 | 否 | 相应候选证据。 |
| `atomicGroupId` | 字符串或 null | 是 | 是 | 须作为一组处理的候选使用同一 ID。 |

### 更新接口候选示例

这是放入 changes 数组的一条完整 Change。提交时使用实际取证得到的 ID、版本和源码位置。

```json
{
  "changeId": "c-interface-1",
  "operation": "UPDATE",
  "objectType": "INTERFACE",
  "objectId": "I-REPORT-TASKS",
  "baseObjectVersionId": "IV-12",
  "targetVersionId": null,
  "confirmationStatus": "CONFIRMED",
  "atomicGroupId": null,
  "evidence": [
    {
      "kind": "FACT",
      "source": "TaskResponse.java:18",
      "excerpt": "tasks 数组中的每条记录均包含 taskId。"
    }
  ],
  "content": {
    "name": "查询任务",
    "description": "返回当前查询范围内的任务",
    "method": "GET",
    "path": "/api/tasks",
    "address": "/api/tasks",
    "serviceCode": "report",
    "requestType": null,
    "responseType": "application/json",
    "inputs": [],
    "outputs": [
      {
        "id": "field-tasks",
        "name": "tasks",
        "path": "tasks",
        "type": "array",
        "location": "body",
        "required": true,
        "nullable": false,
        "meaning": "任务列表",
        "detail": null,
        "validation": null,
        "children": [
          {
            "id": "field-task-id",
            "name": "taskId",
            "path": "tasks[].taskId",
            "type": "string",
            "location": "body",
            "required": true,
            "nullable": false,
            "meaning": "任务标识",
            "detail": null,
            "validation": null,
            "children": []
          }
        ]
      }
    ],
    "errors": [],
    "examples": [
      {
        "id": "example-task-list",
        "name": "返回一条任务",
        "description": "响应包含任务标识",
        "request": "{}",
        "response": "{\"tasks\":[{\"taskId\":\"T1\"}]}"
      }
    ],
    "ruleIds": []
  }
}
```

## 组件基准

此结构也是有界读取快照保存的完整 data。编辑对象时以明确版本的 objects 和 manifest 为准。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `currentVersionId` | 字符串或 null | 是 | 是 | 当前正式组件版本 ID。null 时按首次基线规则处理。 |
| `currentVersion` | 组件版本或 null | 是 | 是 | 当前正式组件版本信息。 |
| `viewedVersion` | 组件版本或 null | 是 | 是 | 本次读取的版本信息。 |
| `manifest` | ManifestEntry[] | 是 | 否 | 版本清单。 |
| `objects` | ObjectVersion[] | 是 | 否 | 清单中固定版本的完整对象正文。 |
| `context` | 对象 | 是 | 否 | 由对象正文组装的知识视图。 |
| `legacyContext` | 对象或 null | 是 | 是 | 首次基线的旧知识快照。已有正式版本时为 null。 |
| `sourceRevision` | 字符串 | 无正式版本时返回 | 否 | 首次基线使用的原始快照摘要。 |
| `pendingDraftIds` | 字符串数组 | 是 | 否 | 最多两条待审草稿 ID。空数组表示已确认无待审草稿。 |
| `registrationObjectId` | 字符串 | 组件未登记时返回 | 否 | 首次登记组件时返回 new:component。 |

## 知识视图

此表描述正式版组装器的知识视图，也用于草稿 before 和 after。首次基线的 legacyContext 由原始知识读取生成，字段受既有登记影响。编辑时用固定对象版本正文。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `component` | 对象 | 清单有组件对象时返回 | 否 | 组件正文派生视图，id 来自组件对象 ID。 |
| `componentDetails` | ComponentDetails | 清单有组件对象时返回 | 否 | 组件详情，取自该组件对象的 details。 |
| `page` | 对象 | 清单有页面对象时返回 | 否 | 页面正文派生视图，id 来自页面对象 ID。 |
| `businessKnowledge` | 知识视图条目数组 | 是 | 否 | 业务知识，按对象正文生成。 |
| `technicalKnowledge` | 知识视图条目数组 | 是 | 否 | 技术知识，按对象正文生成。 |
| `interfaceContexts` | 接口视图条目数组 | 是 | 否 | 接口正文及其关联的知识规则。 |
| `interactions` | 对象数组 | 是 | 否 | 当前组件自己的交互，使用 INTERACTION 正文并包含稳定 id。 |
| `relatedComponents` | 数组 | 是 | 否 | 协作展示字段，正式版组装器初始化为空数组。 |
| `codeLocations` | 数组 | 是 | 否 | 代码位置展示字段，正式版组装器初始化为空数组。 |
| `issues` | 数组 | 是 | 否 | 视图问题，正式版组装器初始化为空数组。 |
| `collaboration` | 协作视图 | 是 | 否 | 按对端组件分组的入站与出站联动。 |

## 知识视图条目

其余字段继承 [KNOWLEDGE 正文](#knowledge)。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `id` | 字符串 | 是 | 否 | 规则稳定对象 ID。 |
| `status` | 枚举 | 是 | 否 | 确认状态，未给出时组装器取 PENDING。 |
| `conditions` | 适用关系数组 | 是 | 否 | 规则适用关系，由 APPLICABILITY 正文组装，每项追加稳定 id。 |

## 接口视图条目

其余字段继承 [INTERFACE 正文](#interface)。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `id` | 字符串 | 是 | 否 | 接口稳定对象 ID。 |
| `interfaceId` | 字符串 | 是 | 否 | 接口稳定对象 ID 的视图字段。 |
| `rules` | 对象数组 | 是 | 否 | 关联知识视图条目，每项追加 knowledgeId。 |

## 协作视图

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `inputs` | 协作分组数组 | 是 | 否 | 对当前组件产生影响的入站联动。 |
| `outputs` | 协作分组数组 | 是 | 否 | 由当前组件触发的出站联动。 |

## 协作分组

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `component` | 对象 | 是 | 否 | 对端组件身份，由联动正文投影提供。 |
| `items` | 对象数组 | 是 | 否 | 该对端组件关联的联动条目，保留联动正文及关联交互可用的动作字段。 |

## 预期待审草稿

expectedPendingDraft 在 MCP 草稿提交时必填。只有基准明确返回 pendingDraftIds: [] 时才填 {}。多个草稿或恢复草稿暂停该组件提交。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `id` | 非空字符串 | 有唯一可替换草稿时是 | 否 | 当前待审草稿 ID。 |
| `revision` | 1 至 2147483647 的整数 | 有唯一可替换草稿时是 | 否 | 已核对的当前修订。 |

## Draft

identity 的业务字段见首次或增量提交文档。payload、requestDigest、objectBases、selectedChanges 和 publishedResult 是内部存储字段。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `id` | 字符串 | 是 | 否 | 草稿 ID。 |
| `systemCode` | 字符串 | 是 | 否 | 所属系统编码。 |
| `projectCode` | 字符串 | 是 | 否 | 所属项目编码。 |
| `componentId` | 字符串或 null | 是 | 是 | 组件数据库 ID。独立对象草稿为 null。 |
| `origin` | 枚举 | 是 | 否 | SESSION、MANUAL、RESTORE 或 MIGRATION。 |
| `status` | 枚举 | 是 | 否 | DRAFT、PUBLISHED 或 DISCARDED。 |
| `revision` | 整数 | 是 | 否 | 草稿当前修订。 |
| `baseVersionId` | 字符串或 null | 是 | 是 | 草稿对应的正式组件基准。 |
| `changes` | Change[] | 是 | 否 | 完整候选清单。 |
| `selectedChangeIds` | 字符串数组 | 是 | 否 | 预览选择的候选 ID。 |
| `before` | 对象 | 是 | 否 | 生效前知识视图。 |
| `after` | 对象 | 是 | 否 | 选中候选的预览视图。 |
| `beforeObjects` | ObjectVersion[] | 是 | 否 | 变更前对象正文。 |
| `afterObjects` | 对象数组 | 是 | 否 | 预览对象正文，待创建对象可能采用临时身份。 |
| `independent` | 布尔值 | 是 | 否 | 是否为独立共享对象草稿。 |
| `issues` | 数组 | 是 | 否 | 预览问题，当前实现返回空数组。 |
| `reviewUrl` | 字符串 | 是 | 否 | 详情页审核链接。 |
| `publishResult` | PublishResult 或 null | 是 | 是 | 发布结果。 |
| `identity` | 对象 | 是 | 否 | 保存的业务请求，包含页面身份和提交基准。 |
| `requestId` | 字符串 | 是 | 否 | 草稿提交幂等键。 |
| `createdAt` | 字符串 | 是 | 否 | 草稿创建时间。 |
| `updatedAt` | 字符串 | 是 | 否 | 草稿更新时间。 |

## PublishResult

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `draftId` | 字符串 | 是 | 否 | 已发布草稿 ID。 |
| `baselineVersionId` | 字符串或 null | 是 | 是 | 本次发布关联的基线版本。 |
| `componentVersionId` | 字符串或 null | 是 | 是 | 本次发布产生的组件版本 ID。 |
| `objectVersionIds` | 对象 | 是 | 否 | 键为 objectType:objectId，值为清单关联的对象版本 ID。 |

## CoveragePlan

使用本地校验脚本生成完整计划。参见 [完整覆盖计划示例](../coverage-plan-example.json) 和 [结构化检查点](../review-checkpoints.md)。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `root` | 非空字符串 | 是 | 否 | 整页用 page，组件子树用页面内组件标识。 |
| `registrySnapshot` | RegistrySnapshot | 本技能生成的计划是 | 否 | 原始页面身份和组件注册表快照。 |
| `discovery` | 对象 | 本技能生成的计划是 | 否 | 按组件索引的指标、联动、接口和字段线索。 |
| `components` | 对象 | 是 | 否 | 按范围内组件索引，值为覆盖计划组件记录。 |

## RegistrySnapshot

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `pageIdentity` | 对象 | 是 | 否 | 页面身份字段见身份与命名。 |
| `components` | 对象 | 是 | 否 | 键为页面内组件 ID，值为注册表组件记录。 |

## 注册表组件记录

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `id` | 非空字符串 | 是 | 否 | 与注册表索引一致的组件标识。 |
| `name` | 非空字符串 | 是 | 否 | 组件名称。 |
| `source` | 非空字符串 | 是 | 否 | 组件源码位置。 |
| `assemblyParents` | 非空字符串数组 | 是 | 否 | 装配父级 ID。直属页面使用 page。 |
| `apiDependencies` | 接口依赖数组 | 否 | 否 | 已核实的直接或上游接口。 |

## 接口依赖

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `role` | 枚举 | 是 | 否 | direct 或 upstream。 |
| `apiId` | 非空字符串 | 是 | 否 | 注册表中的接口标识。 |

## 覆盖计划组件记录

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `items` | 对象 | 是 | 否 | 按必查项键索引的逐项盘点结论。 |
| `review` | 对象 | 本技能生成且无 `validationError` 时必填 | 否 | 指标、联动、接口复核和入站出站结论。 |
| `request` | 对象或 null | 是 | 是 | 组件的完整业务提交请求。无可提交请求时为 null。 |
| `proposedChanges` | Change[] | 离线盘点按产物提供 | 否 | 离线候选。 |
| `validationError` | 非空字符串 | 否 | 否 | 单组件校验失败原因。该记录只含 `validationError`、`items` 和 `request`，所有必查项标为 `blocked`，`evidence` 填该原因，`changeIds` 为空，`request` 为 null。 |

## 覆盖项

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `status` | 枚举 | 是 | 否 | candidate、unchanged、inapplicable 或 blocked。 |
| `evidence` | 非空字符串 | 是 | 否 | 可复核的证据、判定原因或缺口。 |
| `changeIds` | 字符串数组 | 是 | 否 | 覆盖项引用的 changeId。无候选时填 []。 |

## 组件发现记录

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `metrics` | 对象 | 是 | 否 | 以稳定指标键保存可定位的来源。 |
| `interactions` | 对象 | 是 | 否 | 以稳定联动键保存可定位的来源。 |
| `interfaces` | 对象 | 是 | 否 | 以 direct: 或 upstream: 加接口标识保存来源。 |
| `interfaceFields` | 对象 | 否 | 否 | 按接口键索引。内层以字段路径为键，值为 DTO 字段的来源。 |

## 组件复核记录

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `metrics` | 对象 | 是 | 否 | 按指标键索引的指标复核项。 |
| `interactions` | 对象 | 是 | 否 | 按联动键索引的联动复核项。 |
| `interfaces` | 对象 | 是 | 否 | 按接口键索引的接口复核项。 |
| `directions` | 联动方向记录 | 是 | 否 | 组件入站和出站巡查结论。 |

## 联动方向记录

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `inbound` | 非空字符串 | 是 | 否 | 入站联动巡查结论及依据。 |
| `outbound` | 非空字符串 | 是 | 否 | 出站联动巡查结论及依据。 |

## 复核项公共字段

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `item` | 非空字符串 | 是 | 否 | 对应 items 中的覆盖键。 |
| `evidence` | 非空字符串 | 是 | 否 | 核实依据。 |
| `gap` | 非空字符串或 null | 否 | 是 | 具体缺口及补齐条件，已核实时可为 null。 |
| `codeCheck` | 源码核对记录 | 是 | 否 | 对照源码后的结论。 |

## 源码核对记录

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `status` | 枚举 | 是 | 否 | confirmed、corrected、excluded、added 或 unresolved。 |
| `source` | 非空字符串 | 是 | 否 | 实际核对的源码位置。 |
| `finding` | 非空字符串 | 是 | 否 | 代码证明的行为，或仍缺少的证据。 |

## 指标复核项

同时使用 [复核项公共字段](#复核项公共字段)。已排除项保留排除证据。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `kind` | 枚举 | 无缺口时是 | 否 | base 或 derived。 |
| `formula` | 非空字符串 | 派生指标无缺口时是 | 否 | 实际公式。 |
| `dependencies` | 字符串数组 | 派生指标无缺口时是 | 否 | 引用指标的盘点键，禁止循环。 |
| `population` | 非空字符串 | 基础指标无缺口时是 | 否 | 统计对象和集合。 |
| `source` | 非空字符串 | 基础指标无缺口时是 | 否 | 取数来源。 |
| `filter` | 非空字符串 | 基础指标无缺口时是 | 否 | 实际过滤规则。 |
| `window` | 非空字符串 | 基础指标无缺口时是 | 否 | 时间范围。 |
| `grouping` | 非空字符串 | 基础指标无缺口时是 | 否 | 分组条件。 |
| `deduplication` | 非空字符串 | 基础指标无缺口时是 | 否 | 去重条件。 |
| `empty` | 非空字符串 | 基础指标无缺口时是 | 否 | 空值和缺省行为。 |

## 联动复核项

同时使用 [复核项公共字段](#复核项公共字段)。已排除项保留排除证据。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `direction` | 枚举 | 无缺口时是 | 可在受阻时缺省或为 null | inbound 或 outbound。 |
| `source` | 非空字符串 | 无缺口时是 | 否 | 源组件或状态。 |
| `action` | 非空字符串 | 无缺口时是 | 否 | 触发动作。 |
| `state` | 非空字符串 | 无缺口时是 | 否 | 传递的状态或数据。 |
| `target` | 非空字符串 | 无缺口时是 | 否 | 目标组件。 |
| `response` | 非空字符串 | 无缺口时是 | 否 | 目标实际响应。 |

## 接口复核项

同时使用 [复核项公共字段](#复核项公共字段)。item 必须与接口的线索键一致。已排除且未发现 DTO 字段时可以省略字段盘点。

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `identifiedFields` | 字符串数组 | 需盘点字段时是 | 否 | 完整的已识别字段路径。 |
| `fields` | 对象 | 需盘点字段时是 | 否 | 以字段路径为键，值为接口字段复核项。 |
| `noFieldsEvidence` | 非空字符串 | 确认无字段且无缺口时是 | 否 | 没有字段的可复核依据。 |

## 接口字段复核项

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `codeCheck` | 源码核对记录 | 是 | 否 | 该字段的源码核对结论。 |
| `gap` | 非空字符串或 null | 否 | 是 | 字段缺口，须同时汇总到所属接口。 |
| `type` | 非空字符串 | 保留且无缺口时是 | 否 | 字段类型。 |
| `required` | 布尔值 | 保留且无缺口时是 | 否 | 字段是否必须出现在报文中。 |
| `nullable` | 布尔值 | 保留且无缺口时是 | 否 | 字段是否可为 null。 |
| `meaning` | 非空字符串 | 保留且无缺口时是 | 否 | 字段的业务含义。 |

## 提交产物

| 字段 | 类型 | 必填 | 可空 | 值的来源或规则 |
| --- | --- | --- | --- | --- |
| `mode` | 枚举 | 是 | 否 | submission 表示基于服务基准生成，offline 表示离线。 |
| `coveragePlan` | CoveragePlan | 是 | 否 | 完整覆盖计划。 |
| `coverageDigest` | 字符串或 null | 是 | 是 | 完整覆盖计划摘要。 |
| `sourceDigests` | 对象 | 是 | 否 | 来源路径到内容摘要的映射。 |
| `blocked` | 对象 | 是 | 否 | 组件与盘点缺口的映射。 |
| `deferred` | 数组 | 有续办项时返回 | 否 | 等待正式组件 ID 或版本的依赖项。 |
| `submissionBlocked` | 对象 | 有提交阻塞时返回 | 否 | 不能提交的组件及原因。 |
| `submissionReady` | 字符串数组 | 在线模式是 | 否 | 具备提交条件的组件。 |
| `approvedPending` | 对象 | 有已纳入比对的旧草稿时返回 | 否 | 按组件保存旧草稿业务快照。 |
| `reviewDigest` | 字符串 | 是 | 否 | 完整产物摘要。产物校验签发的令牌绑定此值。 |

## 工具清单与令牌

常规提交的 `approvalToken` 来自 `validate_knowledge_coverage`。引用产物提交使用 `validate_knowledge_artifact` 返回的令牌。令牌绑定覆盖摘要、完整计划及计划内请求。产物模式额外绑定 `reviewDigest`。发布核对页面身份、组件标识、请求 ID 和所选候选。令牌有效期 30 分钟，发布成功后按组件和草稿消费。用户批准仍是写入流程的一部分。

## 业务错误码

| code | 标识 | 含义 |
|---|---|---|
| 10100 | KNOWLEDGE_NOT_FOUND | 对象、草稿或版本不存在 |
| 10101 | KNOWLEDGE_SCOPE_MISMATCH | 对象不属于当前系统项目或组件 |
| 10102 | KNOWLEDGE_REVISION_CONFLICT | 草稿修订号已变化，或 expectedPendingDraft 与实际草稿状态不符 |
| 10103 | KNOWLEDGE_BASE_CONFLICT | 组件或编辑对象基准已变化 |
| 10104 | KNOWLEDGE_REFERENCE_INVALID | 引用版本或完整性不合法 |
| 10105 | KNOWLEDGE_DEPENDENCY_INVALID | 关联选择依赖不完整 |
| 10106 | KNOWLEDGE_NO_CHANGE | 没有可发布的实质变更 |
| 10107 | KNOWLEDGE_DRAFT_CLOSED | 草稿已丢弃或不允许修改 |
| 10108 | KNOWLEDGE_REQUEST_CONFLICT | 幂等键被用于不同内容 |
| 10109 | KNOWLEDGE_OBJECT_INVALID | 类型、结构、状态或生命周期不合法 |
| 10110 | KNOWLEDGE_DISABLED | 维护功能尚未启用 |
| 10111 | KNOWLEDGE_PENDING_DRAFTS | 请先处理现有待确认更新 |
| 10000 | VALIDATION_ERROR | 参数校验失败 |
| 99999 | UNKNOWN_ERROR | 处理失败，请稍后重试 |
