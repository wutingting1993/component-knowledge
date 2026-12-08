# submit_knowledge_draft

用于已有正式版本的组件。提交审批通过的完整累计候选，创建 `SESSION` 草稿。匹配到唯一普通待审核草稿时，服务在事务中将旧草稿标记为 `DISCARDED`，保存整份替代草稿。提交后用返回的 `reviewUrl` 进入详情页审核。

- MCP 调用使用 `tools/call`，工具名为 `submit_knowledge_draft`。
- 桥接层校验并移除 `coveragePlan`、`coverageDigest`、`approvalToken`，加入 `origin: "SESSION"`，再 HTTP POST `/api/v1/knowledge/maintenance/drafts/create`。`expectedPendingDraft` 随业务请求转发。

## MCP 请求

| 字段 | 类型 | 必填 | 可空 | 来源或约束 |
| --- | --- | --- | --- | --- |
| `systemCode` | string | 是 | 否 | 非空系统编码，取自[页面身份](common-schema.md#身份与命名) |
| `projectCode` | string | 是 | 否 | 非空项目编码，取自页面身份 |
| `pagePath` | string | 是 | 否 | 页面入口相对前端根目录的路径 |
| `componentId` | string | 是 | 否 | 非空页面内组件标识 |
| `requestId` | string | 是 | 否 | 非空幂等键，原请求重试沿用，内容变更后取新值 |
| `baseVersionId` | string | 是 | 否 | 读取得到的 `currentVersionId`，必须是当前正式组件版本 ID |
| `expectedPendingDraft` | object | 是 | 否 | [预期待审草稿](common-schema.md#预期待审草稿)。审批时无待审核草稿传 `{}`，有一条时传 `id` 和 `revision` |
| `changes` | array<[Change](common-schema.md#change)> | 是 | 否 | 非空、完整累计候选。推断使用 `INFERENCE` 证据并标为 `PENDING` |
| `coveragePlan` | object | 是 | 否 | 原始完整[覆盖计划](common-schema.md#coverageplan)，组件条目的 `request` 与业务请求逐字段相同 |
| `coverageDigest` | string | 是 | 否 | `validate_knowledge_coverage` 返回的非空摘要 |
| `approvalToken` | string | 是 | 否 | 同次覆盖校验返回的非空令牌。实际执行前仍需用户批准本次候选 |

### 生成完整 MCP 调用

下例从[完整覆盖计划示例](../coverage-plan-example.json)原样取出 `MetricsStrip` 的 `request` 及整个计划。进入 `references/contracts` 目录，使用下列命令生成可交给已初始化 MCP 会话的完整 JSON-RPC 消息。两个变量取自对同一计划调用 `validate_knowledge_coverage` 后的[解码响应](common-schema.md#mcp-响应信封)。真实提交使用从当前页面快照生成、经校验且获用户批准的计划。持久化计划的存放位置和有界入口见[提交产物](common-schema.md#提交产物)。

```sh
jq --arg coverageDigest "$coverage_digest" \
   --arg approvalToken "$approval_token" '
  {
    jsonrpc: "2.0",
    id: 18,
    method: "tools/call",
    params: {
      name: "submit_knowledge_draft",
      arguments: (.components.MetricsStrip.request + {
        coveragePlan: .,
        coverageDigest: $coverageDigest,
        approvalToken: $approvalToken
      })
    }
  }
' ../coverage-plan-example.json
```

通过标准输入提交时，将生成的消息用 `jq -c .` 转成单行。首次纳管与交互候选示例使用相同的 MCP 消息格式。

## MCP 解码响应

按 [MCP 响应信封](common-schema.md#mcp-响应信封)解码 `content[0].text`。成功数据为 [Draft](common-schema.md#draft)，其中 `componentId` 为组件数据库 ID，`identity` 保存转发后的请求。审核前 `publishResult` 为 `null`。响应节选如下。

```json
{
  "id": "D1",
  "origin": "SESSION",
  "status": "DRAFT",
  "revision": 1,
  "baseVersionId": "v1",
  "selectedChangeIds": [
    "c-component"
  ],
  "reviewUrl": "/component-detail?knowledgeDraft=D1&knowledgeComponent=MetricsStrip&knowledgeReview=1",
  "publishResult": null
}
```

## 失败与恢复

| 场景 | 恢复 |
| --- | --- |
| MCP 参数、计划、摘要或令牌校验失败 | 核对字段和计划中的 `request`。计划变化或令牌失效时重新校验，重新确认审批 |
| `10102` 草稿基准变化 | 重新读取待审核草稿及修订，更新累计候选及审批 |
| `10103` 正式组件或对象基准变化 | 重新读取组件与相关对象版本，重建候选并重新审批 |
| `10108` 同一幂等键对应不同请求 | 核对已保存的草稿。内容变更后使用新 `requestId` |
| `10111` 有多条待审核草稿或存在恢复草稿 | 由用户先处理现有草稿，再重新读取并审批 |
| 超时或响应不可用 | 先查询组件草稿状态。确认需要重试时，同一请求沿用原 `requestId` |

其他服务错误见[业务错误码](common-schema.md#业务错误码)。
