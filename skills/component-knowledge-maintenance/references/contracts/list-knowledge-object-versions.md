# list_knowledge_object_versions

按对象稳定身份分页列出历史版本。后端为 `POST /api/v1/knowledge/maintenance/objects/history`。

## 请求

| 字段 | 类型 | 必填 | 可空 | 来源或约束 |
| --- | --- | --- | --- | --- |
| `systemCode` | string | 是 | 否 | 对象所属系统编码，非空白。 |
| `projectCode` | string | 是 | 否 | 对象所属项目编码，非空白。 |
| `objectType` | string | 是 | 否 | 清单或搜索结果中的对象类型，非空白。 |
| `objectId` | string | 是 | 否 | 清单或搜索结果中的对象稳定 ID，非空白。 |
| `offset` | integer | 否 | 否 | 非负，默认 `0`。 |
| `limit` | integer | 否 | 否 | 取值 `1` 至 `100`，默认 `20`。 |

## 请求示例

```json
{
  "name": "list_knowledge_object_versions",
  "arguments": {
    "systemCode": "S",
    "projectCode": "P",
    "objectType": "KNOWLEDGE",
    "objectId": "K1",
    "offset": 0,
    "limit": 1
  }
}
```

## 响应

下表描述成功时解码 `content[0].text` 后得到的字段。 [MCP 响应信封](common-schema.md#mcp-响应信封)

| 字段 | 类型 | 返回条件 | 可空 | 含义 |
| --- | --- | --- | --- | --- |
| `items` | array<object> | 成功 | 否 | 完整对象版本，按 `versionNo` 降序，可包含 `BASELINE` 和 `EXPIRED` 版本。 [ObjectVersion](common-schema.md#objectversion) |
| `offset` | integer | 成功 | 否 | 本页起始偏移。 [分页](common-schema.md#分页) |
| `limit` | integer | 成功 | 否 | 本页有效的条数上限。 [分页](common-schema.md#分页) |
| `hasMore` | boolean | 成功 | 否 | 是否有下一页。 [分页](common-schema.md#分页) |

列表用于定位历史版本，引用前仍须按明确版本 ID 回读。 [读取指定对象版本](read-knowledge-object-version.md)

## 响应数据示例

```json
{
  "items": [
    {
      "id": "KV2",
      "systemCode": "S",
      "projectCode": "P",
      "objectType": "KNOWLEDGE",
      "objectId": "K1",
      "versionNo": 2,
      "previousVersionId": "KV1",
      "schemaVersion": 1,
      "versionPurpose": "NORMAL",
      "lifecycleState": "EXPIRED",
      "confirmationStatus": "CONFIRMED",
      "content": {
        "title": "任务口径",
        "type": "BUSINESS",
        "kind": "METRIC_RULE",
        "content": "统计有效任务",
        "source": null
      },
      "evidence": [],
      "draftId": "D2",
      "createdAt": "2026-11-18T03:00:00Z"
    }
  ],
  "offset": 0,
  "limit": 1,
  "hasMore": true
}
```

## 业务错误码

请求身份或分页参数无效时返回 `10000`。范围内没有匹配的历史版本时返回空页。 [MCP 响应信封](common-schema.md#mcp-响应信封) · [业务错误码](common-schema.md#业务错误码)
