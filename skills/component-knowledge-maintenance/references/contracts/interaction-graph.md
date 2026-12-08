# 交互图读取与候选提交

## read_component_interactions

读取当前或明确指定历史版本的交互与联动。当组件尚无正式版本时读取可用的旧资料。该工具为只读。

- MCP 调用使用 `tools/call`，工具名为 `read_component_interactions`。
- 桥接层通过 HTTP POST `/api/v1/knowledge/maintenance/interactions/graph` 读取。桥接层本地使用 `reviewRunId`，其余参数转发给服务。

### MCP 请求

| 字段 | 类型 | 必填 | 可空 | 来源或约束 |
| --- | --- | --- | --- | --- |
| `systemCode` | string | 是 | 否 | 非空系统编码，取自[页面身份](common-schema.md#身份与命名) |
| `projectCode` | string | 是 | 否 | 非空项目编码，取自页面身份 |
| `pagePath` | string | 是 | 否 | 页面入口相对前端根目录的路径 |
| `componentId` | string | 是 | 否 | 非空页面内组件标识 |
| `versionId` | string | 否 | 否 | 非空组件版本 ID。省略时读取当前版本 |
| `reviewRunId` | string | 否 | 否 | 非空任务标识，最长 128 字符。提供时启用[有界读取](bounded-read.md) |

### MCP 调用示例

```json
{
  "jsonrpc": "2.0",
  "id": 20,
  "method": "tools/call",
  "params": {
    "name": "read_component_interactions",
    "arguments": {
      "systemCode": "S",
      "projectCode": "P",
      "pagePath": "src/pages/Report/index.tsx",
      "componentId": "MetricsStrip",
      "versionId": "v1"
    }
  }
}
```

### MCP 解码响应

按 [MCP 响应信封](common-schema.md#mcp-响应信封)解码 `content[0].text`。指定 `reviewRunId` 时先返回[有界快照](bounded-read.md)，快照 `data` 仍采用下表结构。

| 字段 | 类型 | 可空 | 含义 |
| --- | --- | --- | --- |
| `currentVersionId` | string | 是 | 当前正式组件版本 ID。后续提交以该字段为 `baseVersionId` |
| `viewedVersion` | object | 是 | 本次读取的[组件版本](common-schema.md#组件版本)摘要，省略 `manifest` |
| `interactions` | array<object> | 否 | 交互条目，包含 `id`、`action`、触发条件、提供内容及响应。正式版本条目来自清单中的 INTERACTION 正文 |
| `collaboration` | object | 否 | 联动图，按 `inputs` / `outputs` 区分方向。每组包含相关 `component` 与关系 `items` |
| `issues` | array | 否 | 本次上下文的问题列表，未返回问题时为 `[]` |

下面读取历史版本 `v1`，当前正式版本仍为 `v2`。

```json
{
  "currentVersionId": "v2",
  "viewedVersion": {
    "id": "v1",
    "componentId": "component-db-id",
    "versionNo": 1,
    "previousVersionId": null,
    "draftId": "D1",
    "summary": "建立组件基准",
    "restoredFromVersionId": null,
    "current": false,
    "createdAt": "2026-11-01T08:00:00Z"
  },
  "interactions": [],
  "collaboration": {
    "inputs": [],
    "outputs": []
  },
  "issues": []
}
```

### 失败与恢复

`10100` 表示指定版本在当前组件下不存在。重新核对页面身份、组件与版本 ID，仍需该历史版本时保留明确的版本参数。有界快照失效后以同一版本重新读取。其他服务错误见[业务错误码](common-schema.md#业务错误码)。

## submit_interaction_candidates

提交已经审批的交互和联动候选并创建 `SESSION` 草稿。与 [submit_knowledge_draft](submit-knowledge-draft.md) 共用草稿创建、替换、幂等、回读和审核规则。审核发布后，交互与联动同步到基础表。旧对象沿用对象 ID，新对象使用服务端生成的 ID。按交互图中的已发布版本核验，维护流程以草稿发布入口写入。

- MCP 调用使用 `tools/call`，工具名为 `submit_interaction_candidates`。
- 桥接层预校验交互、联动和引用，再走与通用提交相同的 HTTP POST `/api/v1/knowledge/maintenance/drafts/create`。校验后移除 `coveragePlan`、`coverageDigest`、`approvalToken` 并加入 `origin: "SESSION"`。

### MCP 请求

| 字段 | 类型 | 必填 | 可空 | 来源或约束 |
| --- | --- | --- | --- | --- |
| `systemCode` | string | 是 | 否 | 非空系统编码，取自[页面身份](common-schema.md#身份与命名) |
| `projectCode` | string | 是 | 否 | 非空项目编码，取自页面身份 |
| `pagePath` | string | 是 | 否 | 页面入口相对前端根目录的路径 |
| `componentId` | string | 是 | 否 | 非空页面内组件标识 |
| `requestId` | string | 是 | 否 | 非空幂等键，原请求重试沿用，内容变更后取新值 |
| `baseVersionId` | string | 是 | 否 | 读取结果中的 `currentVersionId` |
| `expectedPendingDraft` | object | 是 | 否 | [预期待审草稿](common-schema.md#预期待审草稿)。审批时无待审核草稿传 `{}`，有一条时传 `id` 和 `revision` |
| `changes` | array<[Change](common-schema.md#change)> | 是 | 否 | 非空、完整累计候选，交互专用入口用于 `INTERACTION` 和 `COMPONENT_RELATION` |
| `coveragePlan` | object | 是 | 否 | 原始完整[覆盖计划](common-schema.md#coverageplan)，组件条目的 `request` 与业务请求逐字段相同 |
| `coverageDigest` | string | 是 | 否 | `validate_knowledge_coverage` 返回的非空摘要 |
| `approvalToken` | string | 是 | 否 | 同次覆盖校验返回的非空令牌。实际执行前仍需用户批准本次候选 |

正文结构见 [INTERACTION](common-schema.md#interaction) 和 [COMPONENT_RELATION](common-schema.md#component_relation)。联动的 `interactionId` 取同批交互候选的 `objectId`，新对象时使用其 `new:` 临时键。每条交互或联动携带非空 `evidence` 数组。

候选还包含其他对象类型时，使用通用提交携带整份累计候选。桥接层对交互和联动检查上述专属规则的结构及引用，其他对象由通用候选校验处理。

### 生成完整 MCP 调用

`plan_file` 指向本次经校验和审批的完整 `coveragePlan` 对象的 JSON 文件，结构参见[完整计划示例](../coverage-plan-example.json)。选择已有正式版本且此次累计候选全为交互或联动的组件。`component_id` 取计划中的组件键，摘要与令牌取自同一计划的校验响应。脚本输出完整 JSON-RPC 消息。

```sh
jq --arg componentId "$component_id" \
   --arg coverageDigest "$coverage_digest" \
   --arg approvalToken "$approval_token" '
  .components[$componentId].request as $request
  | if ($request | has("baseVersionId"))
       and ($request.changes | length > 0 and all(
         .objectType == "INTERACTION" or .objectType == "COMPONENT_RELATION"
       )) then
      {
        jsonrpc: "2.0",
        id: 21,
        method: "tools/call",
        params: {
          name: "submit_interaction_candidates",
          arguments: ($request + {
            coveragePlan: .,
            coverageDigest: $coverageDigest,
            approvalToken: $approvalToken
          })
        }
      }
    else error("请选择已有正式版本且只有交互或联动候选的组件") end
' "$plan_file"
```

### MCP 解码响应

按 [MCP 响应信封](common-schema.md#mcp-响应信封)解码 `content[0].text`。成功数据为 [Draft](common-schema.md#draft)。使用返回的 `reviewUrl` 进入审核，发布前交互图沿用正式版本。响应节选如下。

```json
{
  "id": "D2",
  "origin": "SESSION",
  "status": "DRAFT",
  "revision": 1,
  "baseVersionId": "v2",
  "selectedChangeIds": [
    "c-interaction",
    "c-relation"
  ],
  "reviewUrl": "/component-detail?knowledgeDraft=D2&knowledgeComponent=MetricsStrip&knowledgeReview=1",
  "publishResult": null
}
```

### 失败与恢复

桥接层校验失败时，根据候选 `changeId` 核对正文、证据、同批对象引用和目标组件。修正后重新生成并校验完整计划，重新确认审批。正式版本冲突、待审核草稿冲突和超时处理见[通用提交的失败与恢复](submit-knowledge-draft.md#失败与恢复)。
