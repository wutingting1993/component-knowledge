# read_knowledge_object_version

按明确的版本 ID 读取同一系统项目下指定对象版本的完整正文。后端为 `POST /api/v1/knowledge/maintenance/objects/version`。

## 请求

| 字段 | 类型 | 必填 | 可空 | 来源或约束 |
| --- | --- | --- | --- | --- |
| `systemCode` | string | 是 | 否 | 对象所属系统编码，非空白。 |
| `projectCode` | string | 是 | 否 | 对象所属项目编码，非空白。 |
| `objectType` | string | 是 | 否 | 清单或搜索、历史列表中的对象类型，非空白。 |
| `objectId` | string | 是 | 否 | 对象稳定 ID，非空白。 |
| `versionId` | string | 是 | 否 | 清单的 `versionId` 或搜索、历史列表中对象版本的 `id`，非空白且必须属于该对象。 |
| `reviewRunId` | string | 否 | 否 | 同一整理任务共用的随机标识，非空白且最多 128 字符。传入即启用有界模式。 [有界读取](bounded-read.md) |

## 请求示例

```json
{
  "name": "read_knowledge_object_version",
  "arguments": {
    "systemCode": "S",
    "projectCode": "P",
    "objectType": "KNOWLEDGE",
    "objectId": "K1",
    "versionId": "KV1"
  }
}
```

## 响应

下表描述成功时解码 `content[0].text` 后得到的字段。 [MCP 响应信封](common-schema.md#mcp-响应信封)

| 字段 | 类型 | 返回条件 | 可空 | 含义 |
| --- | --- | --- | --- | --- |
| 解码对象 | ObjectVersion | 普通 | 否 | 指定版本的完整对象。逐字段定义见 [ObjectVersion](common-schema.md#objectversion)。 |
| `snapshotId` | string | 有界 | 否 | 32 位十六进制快照 ID。 |
| `artifactPath` | string | 有界 | 否 | 完整响应快照的绝对文件路径。 |
| `summary` | object | 有界 | 否 | 预算允许时摘取版本的 `id` 和 `draftId`。 |

启用有界模式后，使用 `read_knowledge_snapshot` 按字段或路径回读该固定版本。 [有界读取](bounded-read.md)

## 响应数据示例

普通读取。

```json
{
  "id": "KV1",
  "systemCode": "S",
  "projectCode": "P",
  "objectType": "KNOWLEDGE",
  "objectId": "K1",
  "versionNo": 1,
  "previousVersionId": null,
  "schemaVersion": 1,
  "versionPurpose": "NORMAL",
  "lifecycleState": "ACTIVE",
  "confirmationStatus": "PENDING",
  "content": {
    "title": "任务口径",
    "type": "BUSINESS",
    "kind": "METRIC_RULE",
    "content": "统计有效任务",
    "source": null
  },
  "evidence": [],
  "draftId": "D1",
  "createdAt": "2026-11-17T03:00:00Z"
}
```

传入 `reviewRunId` 后的解码结果。

```json
{
  "snapshotId": "0123456789abcdef0123456789abcdef",
  "artifactPath": "/private/tmp/component-knowledge-example/0123456789abcdef0123456789abcdef.json",
  "summary": {
    "id": "KV1",
    "draftId": "D1"
  }
}
```

## 业务错误码

在请求系统项目内查不到版本时返回 `10100`；查到版本但类型或稳定 ID 不符时返回 `10101`。应重新核对完整身份与固定版本 ID 后再读。 [MCP 响应信封](common-schema.md#mcp-响应信封) · [业务错误码](common-schema.md#业务错误码)
