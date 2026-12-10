# 知识快照有界读取

`read_component_knowledge`、`read_component_interactions`、`read_knowledge_object_version` 和 `read_knowledge_draft` 通过可选的 `reviewRunId` 启用有界模式。省略该参数时返回完整响应。桥接层移除该参数后按原 HTTP 契约发起请求。下列响应示例均为 [MCP 文本内容解码后](common-schema.md#mcp-响应信封)的值。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `reviewRunId` | string | 否 | 否 | 当前整理任务生成 | 非空，最多 128 字符。同一次整理使用同一个随机标识 |

### 快照响应

有界读取及 `submit_knowledge_artifact` 返回此结构。桥接层将完整数据写入私有临时目录，程序可以按文件结构直接核对基准。

| 字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `snapshotId` | string | 是 | 否 | 桥接层 | 32 位小写十六进制标识 |
| `artifactPath` | string | 是 | 否 | 桥接层 | 宿主私有临时目录中的快照文件绝对路径 |
| `submissionPath` | string | 条件 | 否 | 桥接层 | 仅组件知识基准快照返回。与该快照对应的提交产物绝对路径 |
| `summary` | object | 条件 | 否 | 快照 `data` | 对象响应才返回，子字段取决于原响应及预算，可为空对象 |
| `summary.currentVersionId` | string | 否 | 是 | 原响应同名字段 | 当前正式版本 ID |
| `summary.sourceRevision` | string | 否 | 否 | 原响应同名字段 | 首次基线源修订 |
| `summary.registrationObjectId` | string | 否 | 否 | 原响应同名字段 | 组件未登记时使用的临时对象键 `new:component` |
| `summary.pendingDraftIds` | array&lt;string&gt; | 否 | 否 | 原响应同名字段 | 待确认草稿 ID 列表 |
| `summary.id` | string | 否 | 否 | 原响应同名字段 | 对象版本或草稿的 ID |
| `summary.draftId` | string | 否 | 是 | 原响应同名字段 | 草稿 ID 或生成该版本的草稿 ID |
| `summary.revision` | integer | 否 | 否 | 原响应同名字段 | 草稿修订号 |
| `summary.status` | string | 否 | 否 | 原响应同名字段 | 草稿状态 |
| `summary.origin` | string | 否 | 否 | 原响应同名字段 | 草稿来源 |
| `summary.baseVersionId` | string | 否 | 是 | 原响应同名字段 | 草稿的正式基准版本 ID |
| `manifestCount` | integer | 条件 | 否 | `data.manifest` | 有数组且响应预算允许时返回元素数 |

| 快照文件字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `reviewRunId` | string | 是 | 否 | 工具参数 | 绑定整理任务 |
| `tool` | string | 是 | 否 | 桥接层 | 生成快照的读取工具名或实际执行的草稿提交工具名 |
| `arguments` | object | 是 | 否 | 桥接层 | 读取快照保存实际 HTTP 参数。提交结果快照保存组件身份四字段 |
| `data` | JSON 值 | 是 | 是 | HTTP `Result.data` | 完整数据，字段含义见相应工具契约 |

单次有界成功结果的 UTF-8 JSON 编码上限为 4,000 字节，包含 MCP 内容包装。桥接进程重启后重新读取快照并比较基准版本或修订。

## read_knowledge_snapshot

MCP 本地工具，按路径分段读取快照文件的 `data`。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `reviewRunId` | string | 是 | 否 | 创建快照时使用的标识 | 非空，最多 128 字符 |
| `snapshotId` | string | 是 | 否 | 快照响应 | 当前进程中同一任务的快照 |
| `section` | array&lt;string&gt; | 是 | 否 | 调用方 | 逐层指定对象键或从 0 开始的十进制数组下标。空数组选择整个 `data` |
| `offset` | integer | 否 | 否 | 上一段 `nextOffset` | 非负字符位置，默认 0。续读时保持其余参数一致 |

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "read_knowledge_snapshot",
    "arguments": {
      "reviewRunId": "review-27",
      "snapshotId": "0123456789abcdef0123456789abcdef",
      "section": [
        "currentVersionId"
      ],
      "offset": 0
    }
  }
}
```

| 响应字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `jsonFragment` | string | 是 | 否 | 桥接层对选中值编码 | 紧凑 JSON 字符串的片段，可能跨字段或字符串 |
| `nextOffset` | integer | 是 | 是 | 桥接层 | 续读字符位置，读完时为 null。按顺序拼接所有片段后解码 |

```json
{
  "jsonFragment": "null",
  "nextOffset": null
}
```

快照标识无效、任务不匹配、路径不存在或下标及续读位置越界时，返回 `isError=true`。核对快照与任务标识、路径或上次续读位置。快照过期时重新读取基准，基准变化时重新核对。

## 大产物校验与提交

通过批量登记获取基准时，使用登记快照 `data.baselines` 下该组件自己的 `snapshotId` 和 `submissionPath`。其用法与单独读取的组件基准相同。

将 `--check-plan` 生成的[完整提交产物](common-schema.md#提交产物)原样复制到组件基准快照的 `submissionPath`。Windows 可使用 PowerShell 的 `Copy-Item -LiteralPath`，或在 `cmd.exe` 用 `copy /b "源文件绝对路径" "submissionPath 的实际值"`。本地校验和提交仅传快照标识等短参数，由 MCP 读取完整文件。保留覆盖计划中的全部候选和盘点项。每个可提交组件使用自己的基准快照及产物路径，并复制同一份已核对的完整批次产物。桥接层只接受常规文件，拒绝符号链接和 Windows 重解析点。

### validate_knowledge_artifact

MCP 本地工具。校验完整产物的 `reviewDigest`、覆盖计划和候选正文，并签发绑定该产物的令牌。快照对应的组件须位于 `submissionReady`。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `reviewRunId` | string | 是 | 否 | 创建快照时使用的标识 | 非空，最多 128 字符 |
| `snapshotId` | string | 是 | 否 | `read_component_knowledge` 的快照响应 | 必须绑定当前整理任务与组件知识基准 |

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "validate_knowledge_artifact",
    "arguments": {
      "reviewRunId": "review-27",
      "snapshotId": "0123456789abcdef0123456789abcdef"
    }
  }
}
```

| 响应字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `coverageDigest` | string | 是 | 否 | 桥接层重新校验覆盖计划 | SHA-256，与产物中的摘要一致 |
| `reviewDigest` | string | 是 | 否 | 完整产物 | SHA-256，与桥接层从产物重算的摘要一致 |
| `approvalToken` | string | 是 | 否 | 桥接层 | 关联覆盖计划及完整产物，供已取得用户审批的后续提交使用 |

```json
{
  "coverageDigest": "74c24455b06f6892ce270fd43d6055c626aa7e9d92802250266ed665cb540a4a2",
  "reviewDigest": "f2476dfdde21514a04152bc547f5978a09558e75ea48cde0f41c7c2027cf7382",
  "approvalToken": "f1bdbd2b6c31b7eb59792497dbf47d63"
}
```

产物缺失、摘要不匹配、覆盖或正文校验失败、组件未达到提交条件或快照无效时返回 `isError=true`。按返回的原因核对本轮产物和生成输入，再重新校验。

### submit_knowledge_artifact

MCP 从同一产物抽取获批组件的请求，按有无 `sourceRevision` 转交[首次基线](submit-initial-knowledge-draft.md)或[增量草稿](submit-knowledge-draft.md)工具。组件必须位于 `submissionReady`，请求身份须与快照一致，正式版本及适用的首次源修订和有序接口须与快照基准相符。后端草稿校验照常执行。此工具保存草稿。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `reviewRunId` | string | 是 | 否 | 创建快照时使用的标识 | 非空，最多 128 字符 |
| `snapshotId` | string | 是 | 否 | `read_component_knowledge` 的快照响应 | 待提交组件的基准快照 |
| `componentId` | string | 是 | 否 | 页面注册表及已获批请求 | 页面内组件标识，非空 |
| `coverageDigest` | string | 是 | 否 | `validate_knowledge_artifact` 响应 | 非空，绑定批准的覆盖计划 |
| `approvalToken` | string | 是 | 否 | `validate_knowledge_artifact` 响应 | 与当前完整产物及覆盖计划相符，通过用户审批后使用 |

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "submit_knowledge_artifact",
    "arguments": {
      "reviewRunId": "review-27",
      "snapshotId": "0123456789abcdef0123456789abcdef",
      "componentId": "MetricsStrip",
      "coverageDigest": "74c24455b06f6892ce270fd43d6055c626aa7e9d92802250266ed665cb540a4a2",
      "approvalToken": "f1bdbd2b6c31b7eb59792497dbf47d63"
    }
  }
}
```

返回[快照响应](#快照响应)，完整草稿位于新快照的 `data`，按[草稿结构](common-schema.md#draft)核对。

```json
{
  "snapshotId": "fedcba9876543210fedcba9876543210",
  "artifactPath": "/private/tmp/component-knowledge-example/fedcba9876543210fedcba9876543210.json",
  "summary": {
    "id": "D1",
    "revision": 1,
    "status": "DRAFT",
    "origin": "SESSION",
    "baseVersionId": "CV1"
  }
}
```

产物、身份、基准或令牌不匹配时，桥接层返回 `isError=true`，后端失败则携带[业务错误码](common-schema.md#业务错误码)。若提交失败或响应不明，先查询该组件的待确认草稿并回读，按 `requestId` 与完整候选确认结果。结果仍无法确认时，按[草稿流程](../draft-workflow.md)使用同一 `requestId` 和完全相同的请求重试。产物或基准变化时重新核对并取得审批。
