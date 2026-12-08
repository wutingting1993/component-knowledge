# read_component_knowledge

读取当前组件的正式知识基准，或获取首次整理所需的旧知识快照与摘要。后端为 `POST /api/v1/knowledge/maintenance/context`。

## 请求

| 字段 | 类型 | 必填 | 可空 | 来源或约束 |
| --- | --- | --- | --- | --- |
| `systemCode` | string | 是 | 否 | 已核实页面身份中的系统编码，非空白。 |
| `projectCode` | string | 是 | 否 | 已核实页面身份中的项目编码，非空白。 |
| `pagePath` | string | 是 | 否 | 页面入口文件相对前端项目根目录的路径，非空白。 |
| `componentId` | string | 是 | 否 | 页面内组件标识，非空白。 |
| `interfaces` | 接口定位项数组 | 否 | 否 | 实际调用的接口清单，保留调用顺序。已核实无接口时传 `[]`。[接口定位项](common-schema.md#接口定位项) |
| `reviewRunId` | string | 否 | 否 | 同一整理任务共用的随机标识，非空白且最多 128 字符。传入即启用有界模式。 [有界读取](bounded-read.md) |

## 请求示例

```json
{
  "name": "read_component_knowledge",
  "arguments": {
    "systemCode": "S",
    "projectCode": "P",
    "pagePath": "src/pages/Report/index.tsx",
    "componentId": "MetricsStrip",
    "interfaces": []
  }
}
```

## 响应

下表描述成功时解码 `content[0].text` 后得到的字段。 [MCP 响应信封](common-schema.md#mcp-响应信封)

| 字段 | 类型 | 返回条件 | 可空 | 含义 |
| --- | --- | --- | --- | --- |
| `currentVersionId` | string | 普通 | 是 | 当前正式组件版本 ID。 |
| `currentVersion` | object | 普通 | 是 | 当前正式版本元数据。 [组件版本](common-schema.md#组件版本) |
| `viewedVersion` | object | 普通 | 是 | 本次查看的版本元数据。该 MCP 工具读取当前版本。 [组件版本](common-schema.md#组件版本) |
| `manifest` | array<object> | 普通 | 否 | 本次查看版本的有序清单，无正式版本时为 `[]`。 [ManifestEntry](common-schema.md#manifestentry) |
| `objects` | array<object> | 普通 | 否 | 清单引用的完整对象正文，无正式版本时为 `[]`。 [ObjectVersion](common-schema.md#objectversion) |
| `context` | 知识视图 | 普通 | 否 | 从清单组装的[知识视图](common-schema.md#知识视图)。 |
| `legacyContext` | object | 普通 | 是 | 无正式版本时为旧知识快照，含 `knowledgeSources` 和 `flowContexts`。有正式版本时为 `null`。 |
| `sourceRevision` | string | 普通且无正式版本 | 否 | 旧知识快照的 SHA-256 摘要，用于首次提交。 |
| `registrationObjectId` | string | 普通且页面已登记、组件未登记 | 否 | 首次登记使用的临时键 `new:component`。此时旧知识快照仍可包含页面和接口共享知识。 |
| `pendingDraftIds` | array<string> | 普通 | 否 | 按更新时间、ID 降序返回最多两条待确认草稿的 ID。组件未登记时为 `[]`。 |
| `snapshotId` | string | 有界 | 否 | 32 位十六进制快照 ID。 |
| `artifactPath` | string | 有界 | 否 | 完整响应快照的绝对文件路径。 |
| `submissionPath` | string | 有界 | 否 | 经核对的提交产物可写入的绝对路径。 |
| `summary` | object | 有界 | 否 | 预算允许时摘取 `currentVersionId`、`sourceRevision`、`registrationObjectId`、`pendingDraftIds`。 |
| `manifestCount` | integer | 有界且响应预算允许 | 否 | 清单条目数，非负。 |

`pendingDraftIds` 为空时可新建草稿，一条时先回读完整草稿再合并，两条时先处理现有待确认草稿。仅有身份骨架的成功读取属于首次盘点。读取未登记组件时，登记发生在后续首次草稿提交。 [组件基准](common-schema.md#组件基准)

传入 `reviewRunId` 后，使用 `read_knowledge_snapshot` 或快照文件核对完整基准、实际接口顺序和待确认草稿。 [有界读取](bounded-read.md)

## 响应数据示例

普通读取，页面已登记且组件尚未登记。上下文正文节选。

```json
{
  "currentVersionId": null,
  "currentVersion": null,
  "viewedVersion": null,
  "manifest": [],
  "objects": [],
  "context": {
    "businessKnowledge": [],
    "interfaceContexts": []
  },
  "legacyContext": {
    "knowledgeSources": {},
    "flowContexts": []
  },
  "sourceRevision": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
  "registrationObjectId": "new:component",
  "pendingDraftIds": []
}
```

同一组件启用有界模式时的解码结果。

```json
{
  "snapshotId": "0123456789abcdef0123456789abcdef",
  "artifactPath": "/private/tmp/component-knowledge-example/0123456789abcdef0123456789abcdef.json",
  "submissionPath": "/private/tmp/component-knowledge-example/0123456789abcdef0123456789abcdef.submission.json",
  "summary": {
    "currentVersionId": null,
    "sourceRevision": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
    "registrationObjectId": "new:component",
    "pendingDraftIds": []
  },
  "manifestCount": 0
}
```

## 业务错误码

`10100` 时核对页面登记与请求身份。若清单引用缺失或不合法，后端返回 `10104`。参数或桥接错误、功能关闭等失败均应停止基准判断，待纠正后重新读取。 [MCP 响应信封](common-schema.md#mcp-响应信封) · [业务错误码](common-schema.md#业务错误码)
