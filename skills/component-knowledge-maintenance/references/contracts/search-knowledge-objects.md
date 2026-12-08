# search_knowledge_objects

在同一系统项目内分页查找知识对象。后端为 `POST /api/v1/knowledge/maintenance/objects/search`。

## 请求

| 字段 | 类型 | 必填 | 可空 | 来源或约束 |
| --- | --- | --- | --- | --- |
| `systemCode` | string | 是 | 否 | 搜索范围的系统编码，非空白。 |
| `projectCode` | string | 是 | 否 | 搜索范围的项目编码，非空白。 |
| `objectType` | string | 否 | 否 | 指定对象类型筛选，非空字符串。 |
| `keyword` | string | 否 | 否 | 在存储的版本正文中查找，非空字符串。 |
| `offset` | integer | 否 | 否 | 非负，默认 `0`。 |
| `limit` | integer | 否 | 否 | 取值 `1` 至 `100`，默认 `20`。 |

## 请求示例

```json
{
  "name": "search_knowledge_objects",
  "arguments": {
    "systemCode": "S",
    "projectCode": "P",
    "objectType": "KNOWLEDGE",
    "keyword": "任务",
    "offset": 0,
    "limit": 20
  }
}
```

## 响应

下表描述成功时解码 `content[0].text` 后得到的字段。 [MCP 响应信封](common-schema.md#mcp-响应信封)

| 字段 | 类型 | 返回条件 | 可空 | 含义 |
| --- | --- | --- | --- | --- |
| `items` | array<object> | 成功 | 否 | 完整对象版本，按类型、对象 ID 升序。 [ObjectVersion](common-schema.md#objectversion) |
| `offset` | integer | 成功 | 否 | 本页起始偏移。 [分页](common-schema.md#分页) |
| `limit` | integer | 成功 | 否 | 本页有效的条数上限。 [分页](common-schema.md#分页) |
| `hasMore` | boolean | 成功 | 否 | 是否有下一页。 [分页](common-schema.md#分页) |

每个对象只考虑最新的 `NORMAL` 版本，该版本须为 `ACTIVE` 且满足筛选条件。列表用于定位对象及版本，引用前仍须按明确版本 ID 回读。 [读取指定对象版本](read-knowledge-object-version.md)

## 响应数据示例

```json
{
  "items": [],
  "offset": 0,
  "limit": 20,
  "hasMore": false
}
```

## 业务错误码

空结果是正常分页。系统项目或分页参数无效时返回 `10000`，核对范围与分页参数后重读。 [MCP 响应信封](common-schema.md#mcp-响应信封) · [业务错误码](common-schema.md#业务错误码)
