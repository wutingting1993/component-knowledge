# read_knowledge_draft

读取已保存草稿、当前修订、预览、审核地址及发布结果。后端为 `POST /api/v1/knowledge/maintenance/drafts/read`。

## 请求

| 字段 | 类型 | 必填 | 可空 | 来源或约束 |
| --- | --- | --- | --- | --- |
| `systemCode` | string | 是 | 否 | 草稿所属系统编码，非空白。 |
| `projectCode` | string | 是 | 否 | 草稿所属项目编码，非空白。 |
| `draftId` | string | 是 | 否 | 提交响应或待确认草稿清单中的 ID，非空白。 |
| `reviewRunId` | string | 否 | 否 | 同一整理任务共用的随机标识，非空白且最多 128 字符。传入即启用有界模式。 [有界读取](bounded-read.md) |

## 请求示例

```json
{
  "name": "read_knowledge_draft",
  "arguments": {
    "systemCode": "S",
    "projectCode": "P",
    "draftId": "D1"
  }
}
```

## 响应

下表描述成功时解码 `content[0].text` 后得到的字段。 [MCP 响应信封](common-schema.md#mcp-响应信封)

| 字段 | 类型 | 返回条件 | 可空 | 含义 |
| --- | --- | --- | --- | --- |
| 解码对象 | Draft | 普通 | 否 | 完整草稿，默认按全部候选生成预览。逐字段定义见 [Draft](common-schema.md#draft)。 |
| `snapshotId` | string | 有界 | 否 | 32 位十六进制快照 ID。 |
| `artifactPath` | string | 有界 | 否 | 完整响应快照的绝对文件路径。 |
| `summary` | object | 有界 | 否 | 预算允许时摘取草稿的 `id`、`revision`、`status`、`origin`、`baseVersionId`。 |

启用有界模式时，可用 `read_knowledge_snapshot` 按候选项回读。核对首次登记草稿时，使用 `identity` 与 `beforeObjects` 核对 COMPONENT 的 CREATE 已转为 UPDATE、候选 `objectId` 已绑定 `Draft.componentId`。同时核对指向该组件的 `APPLICABILITY.content.targetId`（`targetType` 为 `COMPONENT`）与 `COMPONENT_RELATION.content.targetComponentId` 是否已替换为该数据库 ID。交互的 `content.componentId` 应独立核对其归属为正式组件 ID。随后按 `changeId` 比对完整候选。 [有界读取](bounded-read.md)

## 响应数据示例

普通读取（草稿节选）。

```json
{
  "id": "D1",
  "systemCode": "S",
  "projectCode": "P",
  "componentId": "C1",
  "origin": "SESSION",
  "status": "DRAFT",
  "revision": 1,
  "baseVersionId": "CV1",
  "selectedChangeIds": [
    "c1"
  ],
  "reviewUrl": "/component-detail?knowledgeDraft=D1&knowledgeComponent=MetricsStrip&knowledgeReview=1",
  "publishResult": null
}
```

传入 `reviewRunId` 后的解码结果。

```json
{
  "snapshotId": "0123456789abcdef0123456789abcdef",
  "artifactPath": "/private/tmp/component-knowledge-example/0123456789abcdef0123456789abcdef.json",
  "summary": {
    "id": "D1",
    "revision": 1,
    "status": "DRAFT",
    "origin": "SESSION",
    "baseVersionId": "CV1"
  }
}
```

## 业务错误码

草稿在请求系统项目内不可查时返回 `10100`，核对 `draftId` 和系统项目范围。读取失败时暂停候选比对，待重新取得完整草稿后再验证。 [MCP 响应信封](common-schema.md#mcp-响应信封) · [业务错误码](common-schema.md#业务错误码)
