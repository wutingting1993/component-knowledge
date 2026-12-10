# 知识入库与全流程核验工具

本页按工具索引请求、响应与错误处理。每份工具契约按字段逐行定义类型、必填、可空和来源，嵌套结构引用 [通用契约定义](common-schema.md)。带 HTTP 端点的工具统一通过 POST 转发，路径前缀为 `/api/v1/knowledge/maintenance`。本地工具由 MCP 桥接层处理。

## 入库链路

| 阶段 | 写入表 | 触发 |
|---|---|---|
| 批量登记页面组件 | `knowledge_component` | `register_page_components` |
| 候选提交 | `knowledge_change_draft`；首次登记另写 `knowledge_component` | `submit_initial_knowledge_draft` / `submit_knowledge_draft` / `submit_interaction_candidates` |
| 发布 | `knowledge_object_version`、`knowledge_component_version`、`knowledge_component_reference`、`knowledge_change_draft`（置 PUBLISHED） | `publish_approved_draft` 或详情页发布 |
| 交互回写 | `knowledge_component_interaction`、`knowledge_component_relation` | 发布事务内，由 `InteractionSyncSupport` 同事务执行 |
| 基础表准备 | 其余 11 张 legacy 表 | `upsert_legacy_record` / `delete_legacy_record`（需管理开关） |

所有写入都在应用服务事务内；发布失败时版本写入与交互回写一起回滚。

## 工具清单

| 工具 | 后端端点 | 契约文档 |
| --- | --- | --- |
| `knowledge_coverage_scope` | 本地 | [请求与响应](workflow-tools.md#knowledge_coverage_scope) |
| `validate_knowledge_coverage` | 本地 | [请求与响应](workflow-tools.md#validate_knowledge_coverage) |
| `register_page` | `/register` | [请求与响应](register-page.md) |
| `register_page_components` | `/components/register` | [请求与响应](register-page-components.md) |
| `read_component_knowledge` | `/context` | [请求与响应](read-component-knowledge.md) |
| `search_knowledge_objects` | `/objects/search` | [请求与响应](search-knowledge-objects.md) |
| `read_component_interactions` | `/interactions/graph` | [请求与响应](interaction-graph.md#read_component_interactions) |
| `read_knowledge_object_version` | `/objects/version` | [请求与响应](read-knowledge-object-version.md) |
| `list_knowledge_object_versions` | `/objects/history` | [请求与响应](list-knowledge-object-versions.md) |
| `submit_knowledge_draft` | `/drafts/create` | [请求与响应](submit-knowledge-draft.md) |
| `submit_interaction_candidates` | `/drafts/create` | [请求与响应](interaction-graph.md#submit_interaction_candidates) |
| `submit_initial_knowledge_draft` | `/baseline` | [请求与响应](submit-initial-knowledge-draft.md) |
| `read_knowledge_draft` | `/drafts/read` | [请求与响应](read-knowledge-draft.md) |
| `read_knowledge_snapshot` | 本地 | [请求与响应](bounded-read.md#read_knowledge_snapshot) |
| `validate_knowledge_artifact` | 本地 | [请求与响应](bounded-read.md#validate_knowledge_artifact) |
| `submit_knowledge_artifact` | 本地 | [请求与响应](bounded-read.md#submit_knowledge_artifact) |
| `list_knowledge_drafts` | `/drafts/list` | [请求与响应](workflow-tools.md#list_knowledge_drafts) |
| `list_component_versions` | `/versions` | [请求与响应](workflow-tools.md#list_component_versions) |
| `read_legacy_record` | `/legacy/get` | [请求与响应](legacy-tools.md#read_legacy_record) |
| `list_legacy_records` | `/legacy/list` | [请求与响应](legacy-tools.md#list_legacy_records) |
| `upsert_legacy_record` | `/legacy/upsert` | [请求与响应](legacy-tools.md#upsert_legacy_record) |
| `delete_legacy_record` | `/legacy/delete` | [请求与响应](legacy-tools.md#delete_legacy_record) |
| `publish_approved_draft` | `/drafts/publish` | [请求与响应](workflow-tools.md#publish_approved_draft) |
| `discard_knowledge_draft` | `/drafts/discard` | [请求与响应](workflow-tools.md#discard_knowledge_draft) |

`entity` 只接受 `LegacyEntity` 的 14 个枚举名；`keys` / `filters` / `row` 的字段名必须在对应表白名单内，否则桥接层或后端返回 10000。`COMPONENT_INTERACTION` 与 `COMPONENT_RELATION` 由发布事务维护，禁止通过 legacy 写工具修改；只读核验仍允许。

首次基线可为已有页面登记记录建立页面对象版本。发布响应的 `objectVersionIds` 来自最终版本清单，实际业务变更以选中的候选为准。发布后规则的 `confirmationStatus` 保留其已核实状态。

## 守卫与确认

- 基础表写工具默认关闭。必须设置 `KNOWLEDGE_MCP_ENABLE_ADMIN_WRITES=true` 才能调用；`confirmWrite` 必须显式为 `true`。
- `publish_approved_draft` 的 `confirmPublish` 必须显式为 `true`；`approvalToken` 为必填，且必须绑定同一组件的页面身份、`requestId` 与所选 `changeIds`。令牌有效期 30 分钟；发布成功后按 `(componentId, draftId)` 消费，同一计划的其他组件或新草稿仍可复用同一令牌，业务失败不消费；进程重启后需重新校验。
- 发布仍需用户明确批准。用户可以在详情页确认，也可以在会话中明确要求发布后由工具执行；发起整理的指令、沉默或超时不构成发布批准。
- `approvalToken` 只防误用，不是用户身份认证；后端 `/drafts/publish` 仍需鉴权才能构成安全边界。
- `discard_knowledge_draft` 必须携带当前 `revision`，防止丢弃已变化的草稿。
- 版本表不开放通用 CRUD；正式内容只能通过草稿发布产生，避免绕过版本链。

## 核验顺序

1. `read_knowledge_draft` 看草稿状态、审核地址与发布结果。
2. `publish_approved_draft` 后再次 `read_component_knowledge`，确认 `currentVersionId` 已更新。
3. `list_component_versions` 核验正式版本清单与版本号。
4. `read_legacy_record` / `list_legacy_records` 核验交互回写结果与基础表准备数据。
5. `list_knowledge_drafts` 确认没有遗留待确认草稿。
