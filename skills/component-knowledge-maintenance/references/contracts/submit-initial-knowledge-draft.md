# submit_initial_knowledge_draft

用于没有正式版本的组件。提交审批通过的完整累计候选，创建 `MIGRATION` 草稿。组件身份尚未登记时，身份登记与草稿写入处于同一事务。后续丢弃草稿时保留已登记的组件身份。基线版本须在详情页审核发布后生效。

- MCP 调用使用 `tools/call`，工具名为 `submit_initial_knowledge_draft`。
- 桥接层校验并移除 `coveragePlan`、`coverageDigest`、`approvalToken`，再 HTTP POST `/api/v1/knowledge/maintenance/baseline`。`expectedPendingDraft` 随业务请求转发，`origin` 由服务设为 `MIGRATION`。

## MCP 请求

| 字段 | 类型 | 必填 | 可空 | 来源或约束 |
| --- | --- | --- | --- | --- |
| `systemCode` | string | 是 | 否 | 非空系统编码，取自[页面身份](common-schema.md#身份与命名) |
| `projectCode` | string | 是 | 否 | 非空项目编码，取自页面身份 |
| `pagePath` | string | 是 | 否 | 页面入口相对前端根目录的路径 |
| `componentId` | string | 是 | 否 | 非空页面内组件标识 |
| `requestId` | string | 是 | 否 | 非空幂等键，原请求重试沿用，内容变更后取新值 |
| `sourceRevision` | string | 是 | 否 | [组件基准读取](read-component-knowledge.md)返回的非空快照摘要 |
| `interfaces` | array<[接口定位项](common-schema.md#接口定位项)> | 是 | 否 | 接口项内容及顺序与组件基准读取一致。明确无接口时传 `[]` |
| `expectedPendingDraft` | object | 是 | 否 | [预期待审草稿](common-schema.md#预期待审草稿)。审批时无待审核草稿传 `{}`，有一条时传 `id` 和 `revision` |
| `changes` | array<[Change](common-schema.md#change)> | 是 | 否 | 非空、完整累计候选。推断使用 `INFERENCE` 证据并标为 `PENDING` |
| `coveragePlan` | object | 是 | 否 | 原始完整[覆盖计划](common-schema.md#coverageplan)，组件条目的 `request` 与业务请求逐字段相同 |
| `coverageDigest` | string | 是 | 否 | `validate_knowledge_coverage` 返回的非空摘要 |
| `approvalToken` | string | 是 | 否 | 同次覆盖校验返回的非空令牌。实际执行前仍需用户批准本次候选 |

初次基线请求省略 `baseVersionId` 与 `meta`。若读取得到 `registrationObjectId: "new:component"`，用该值作为 `COMPONENT CREATE` 的 `objectId`，`baseObjectVersionId` 和 `targetVersionId` 均传 `null`。同一草稿中，`APPLICABILITY` 的组件 `targetId` 和 `COMPONENT_RELATION.targetComponentId` 可以复用此临时键。后端将组件候选转为对登记 ID 的 `UPDATE`，并绑定这两类引用。

`INTERACTION.content.componentId` 需要已有的正式组件数据库 ID。使用 [register_page_components](register-page-components.md) 提前取得 ID 后，读取登记后的基准，可将交互及联动纳入同一份首次草稿。沿用随首次草稿登记组件的调用，须在登记及回读后再提交依赖正式 ID 的交互。

### 生成完整 MCP 调用

从本次获批计划文件取出首次基线的组件 `request`，保留其中的 `sourceRevision`、有序 `interfaces` 和 `expectedPendingDraft`。`plan_file` 指向本次真实 `coveragePlan` 对象的 JSON 文件，其结构与[完整计划示例](../coverage-plan-example.json)一致。`component_id` 为计划中的组件键，摘要与令牌取自同一计划的校验响应。脚本生成完整 JSON-RPC 消息。可通过[提交产物](common-schema.md#提交产物)提供大计划。

```sh
jq --arg componentId "$component_id" \
   --arg coverageDigest "$coverage_digest" \
   --arg approvalToken "$approval_token" '
  .components[$componentId].request as $request
  | if ($request | has("sourceRevision")) then
      {
        jsonrpc: "2.0",
        id: 19,
        method: "tools/call",
        params: {
          name: "submit_initial_knowledge_draft",
          arguments: ($request + {
            coveragePlan: .,
            coverageDigest: $coverageDigest,
            approvalToken: $approvalToken
          })
        }
      }
    else error("所选组件缺少首次基线请求") end
' "$plan_file"
```

## MCP 解码响应

按 [MCP 响应信封](common-schema.md#mcp-响应信封)解码 `content[0].text`。成功数据为 [Draft](common-schema.md#draft)，其中 `componentId` 为持久化组件数据库 ID，`baseVersionId` 为 `null`。存在唯一匹配的普通待审核草稿时，响应为整份替代草稿。审核前 `publishResult` 为 `null`。响应节选如下。

```json
{
  "id": "D1",
  "componentId": "component-db-id",
  "origin": "MIGRATION",
  "status": "DRAFT",
  "revision": 1,
  "baseVersionId": null,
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
| `10103` 快照摘要或正式基准变化 | 按原接口顺序重新读取组件。若已产生正式版本，改用 [submit_knowledge_draft](submit-knowledge-draft.md)，并按新基准重新审批 |
| `10102` 待审核草稿与审批时的状态不一致 | 回读现有草稿及修订，更新候选和审批 |
| `10111` 有多条待审核草稿或存在恢复草稿 | 由用户先处理现有草稿，再重新读取并审批 |
| MCP 参数、计划、摘要或令牌校验失败 | 核对字段和计划中的 `request`，重新校验并确认审批 |
| `10108` 同一幂等键对应不同请求 | 核对已保存的草稿。内容变更后使用新 `requestId` |
| 超时或响应不可用 | 先按页面内组件标识查草稿及登记状态。确认需要重试时，同一请求沿用原 `requestId` |

其他服务错误见[业务错误码](common-schema.md#业务错误码)。
