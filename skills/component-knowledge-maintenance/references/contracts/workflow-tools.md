# 覆盖、草稿与版本工具

本地覆盖工具由 MCP 桥接进程执行。其余工具通过 `POST /api/v1/knowledge/maintenance` 下的对应路径访问服务。成功样例为 [MCP 文本内容解码后](common-schema.md#mcp-响应信封)的值。业务失败通过 MCP 工具错误报告[业务码](common-schema.md#业务错误码)。

## knowledge_coverage_scope

MCP 本地只读工具。按整页或组件子树生成盘点项，组件以子组件在前的顺序返回，共享组件去重。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `systemCode` | string | 是 | 否 | 项目登记 | 非空系统编码 |
| `projectCode` | string | 是 | 否 | 项目登记 | 非空项目编码 |
| `pagePath` | string | 是 | 否 | 页面登记 | 非空页面路径，精确匹配 |
| `root` | string | 是 | 否 | 整理范围 | 固定值 page 表示整页，其余值必须是注册表内的组件 ID |
| `registrySnapshot` | object | 否 | 否 | 会话注册表快照 | 提供时优先使用，跳过本地查找 |
| `frontendRoot` | string | 缺少快照时是 | 否 | 前端项目根目录 | MCP 可访问的绝对路径，按项目内相对路径 `pagePath` 定位入口、注册表和运行配置 |

动态读取时可将下方请求的 `registrySnapshot` 字段替换为 `"frontendRoot": "/workspace/web"`，返回结构相同。两者均缺失、入口越界、注册表或运行配置无法唯一定位、身份不符时返回 MCP 工具错误，无 HTTP 业务码。

会话快照字段见 [RegistrySnapshot](common-schema.md#registrysnapshot)。注册表中的页面身份必须与请求一致。

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "knowledge_coverage_scope",
    "arguments": {
      "systemCode": "S",
      "projectCode": "P",
      "pagePath": "src/pages/Report/index.tsx",
      "root": "page",
      "registrySnapshot": {
        "pageIdentity": {
          "systemCode": "S",
          "projectCode": "P",
          "pagePath": "src/pages/Report/index.tsx"
        },
        "components": {
          "MetricsStrip": {
            "id": "MetricsStrip",
            "name": "核心指标总览",
            "source": "src/MetricsStrip.tsx",
            "assemblyParents": [
              "page"
            ],
            "apiDependencies": []
          }
        }
      }
    }
  }
}
```

| 字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| 数组元素 | object | 是 | 否 | 覆盖范围 | 组件盘点项，整页没有登记组件时数组为空 |
| `componentId` | string | 是 | 否 | 注册表 | 页面内组件标识 |
| `source` | string | 是 | 否 | 注册表 | 源码位置 |
| `name` | string | 是 | 否 | 注册表 | 组件名称 |
| `requiredItems` | array&lt;string&gt; | 是 | 否 | 覆盖规则和接口依赖 | 固定的知识对象类别及 direct:接口标识、upstream:接口标识 |

```json
[
  {
    "componentId": "MetricsStrip",
    "source": "src/MetricsStrip.tsx",
    "name": "核心指标总览",
    "requiredItems": [
      "COMPONENT",
      "PAGE",
      "FLOW",
      "KNOWLEDGE",
      "INTERFACE",
      "APPLICABILITY",
      "PAGE_FLOW",
      "INTERACTION",
      "COMPONENT_RELATION"
    ]
  }
]
```

页面身份或入口不匹配、装配关系缺失、循环或存在不可达组件时返回 `isError=true`。核对登记和已取证的装配信息，重新生成快照或修正绑定后重试。

## validate_knowledge_coverage

MCP 本地工具。校验整批覆盖和候选，生成用于草稿审批流程的摘要及进程内令牌。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `systemCode` | string | 是 | 否 | 项目登记 | 非空系统编码 |
| `projectCode` | string | 是 | 否 | 项目登记 | 非空项目编码 |
| `pagePath` | string | 是 | 否 | 页面登记 | 非空页面路径，精确匹配 |
| `coveragePlan` | object | 是 | 否 | --check-plan 生成的提交产物 | 传完整计划并保留证据、处置、候选及草稿基准。见 [CoveragePlan](common-schema.md#coverageplan) |

在 `skills/component-knowledge-maintenance/references` 下执行下例，可从随附的 [coverage-plan-example.json](../coverage-plan-example.json) 生成完整的 MCP 请求。实际使用时从本次提交产物读取 `coveragePlan`。

```python
import json
from pathlib import Path

plan = json.loads(Path("coverage-plan-example.json").read_text(encoding="utf-8"))
page = plan["registrySnapshot"]["pageIdentity"]
message = {
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/call",
    "params": {
        "name": "validate_knowledge_coverage",
        "arguments": {
            **page,
            "coveragePlan": plan,
        },
    },
}
print(json.dumps(message, ensure_ascii=False, indent=2))
```

| 字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `coverageDigest` | string | 是 | 否 | 桥接层 | 对页面身份、范围及完整计划计算的 SHA-256 |
| `approvalToken` | string | 是 | 否 | 桥接层 | 绑定页面、计划及候选组件的请求编号和候选变更 ID，30 分钟内在签发进程有效 |

```json
{
  "coverageDigest": "d73bed238ab21e58a9e92823d95fb522cc366c9f6470cb62114c24adcab9f515",
  "approvalToken": "f1bdbd2b6c31b7eb59792497dbf47d63"
}
```

覆盖遗漏、证据缺失、候选归属冲突或请求身份和基准字段不合法时返回 `isError=true`，按错误定位修正盘点或候选并重新生成和校验。用户批准对应的计划或发布选择后，使用令牌执行已授权的操作。

## list_knowledge_drafts

`POST /api/v1/knowledge/maintenance/drafts/list`。按更新时间和草稿 ID 降序返回组件的 `DRAFT` 草稿摘要。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `systemCode` | string | 是 | 否 | 项目登记 | 非空系统编码 |
| `projectCode` | string | 是 | 否 | 项目登记 | 非空项目编码 |
| `pagePath` | string | 是 | 否 | 页面登记 | 非空页面路径，精确匹配 |
| `componentId` | string | 是 | 否 | 注册表 | 页面内组件标识，非空 |
| `offset` | integer | 否 | 否 | 调用方 | 从 0 开始的记录偏移，默认 0 |
| `limit` | integer | 否 | 否 | 调用方 | 每页 1 至 100 条，默认 20 |

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "list_knowledge_drafts",
    "arguments": {
      "systemCode": "S",
      "projectCode": "P",
      "pagePath": "src/pages/Report/index.tsx",
      "componentId": "MetricsStrip",
      "offset": 0,
      "limit": 20
    }
  }
}
```

| 字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `items` | array&lt;object&gt; | 是 | 否 | 后端 | 本页草稿摘要，可为空数组 |
| `offset` | integer | 是 | 否 | 后端 | 本页偏移 |
| `limit` | integer | 是 | 否 | 后端 | 本页大小上限 |
| `hasMore` | boolean | 是 | 否 | 后端 | 存在后续记录时为 true |
| `total` | integer | 是 | 否 | 后端 | 该组件待确认草稿总数 |
| `items[].id` | string | 是 | 否 | 草稿 | 草稿 ID |
| `items[].origin` | string | 是 | 否 | 草稿 | SESSION、MANUAL、RESTORE 或 MIGRATION |
| `items[].revision` | integer | 是 | 否 | 草稿 | 当前修订号 |
| `items[].baseVersionId` | string | 是 | 是 | 草稿 | 创建时的正式基准版本 ID，首次可为 null |
| `items[].createdAt` | string | 是 | 否 | 草稿 | ISO 8601 UTC 创建时间 |
| `items[].updatedAt` | string | 是 | 否 | 草稿 | ISO 8601 UTC 更新时间 |
| `items[].changeCount` | integer | 是 | 否 | 草稿候选 | 候选条数 |
| `items[].summary` | string | 是 | 否 | 草稿候选 | 操作与对象标题或 ID 组成的摘要，至多 100 个 Unicode 码点 |

```json
{
  "items": [
    {
      "id": "D1",
      "origin": "SESSION",
      "revision": 1,
      "baseVersionId": "CV1",
      "createdAt": "2026-01-01T12:00:00Z",
      "updatedAt": "2026-01-01T12:00:00Z",
      "changeCount": 1,
      "summary": "修改C1"
    }
  ],
  "offset": 0,
  "limit": 20,
  "hasMore": false,
  "total": 1
}
```

`hasMore=true` 时以 `offset + limit` 查询下一页。候选全文与审核地址由对应的 [read_knowledge_draft](read-knowledge-draft.md) 返回。遇到 `10100` 核对组件是否已登记及页面身份是否准确，遇到 `10000` 核对请求与分页，遇到 `10110` 联系维护人员。

## list_component_versions

`POST /api/v1/knowledge/maintenance/versions`。按版本号降序分页返回组件的正式版本，可用 `current` 核验当前版本标记。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `systemCode` | string | 是 | 否 | 项目登记 | 非空系统编码 |
| `projectCode` | string | 是 | 否 | 项目登记 | 非空项目编码 |
| `pagePath` | string | 是 | 否 | 页面登记 | 非空页面路径，精确匹配 |
| `componentId` | string | 是 | 否 | 注册表 | 页面内组件标识，非空 |
| `offset` | integer | 否 | 否 | 调用方 | 从 0 开始的记录偏移，默认 0 |
| `limit` | integer | 否 | 否 | 调用方 | 每页 1 至 100 条，默认 20 |

```json
{
  "jsonrpc": "2.0",
  "id": 4,
  "method": "tools/call",
  "params": {
    "name": "list_component_versions",
    "arguments": {
      "systemCode": "S",
      "projectCode": "P",
      "pagePath": "src/pages/Report/index.tsx",
      "componentId": "MetricsStrip",
      "offset": 0,
      "limit": 20
    }
  }
}
```

| 字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `items` | array&lt;object&gt; | 是 | 否 | 后端 | 本页组件版本，字段见下表 |
| `offset` | integer | 是 | 否 | 后端 | 本页偏移 |
| `limit` | integer | 是 | 否 | 后端 | 本页大小上限 |
| `hasMore` | boolean | 是 | 否 | 后端 | 存在后续记录时为 true |
| `items[].id` | string | 是 | 否 | 组件版本 | 版本 ID |
| `items[].componentId` | string | 是 | 否 | 组件版本 | 组件数据库 ID |
| `items[].versionNo` | integer | 是 | 否 | 组件版本 | 组件内递增版本号 |
| `items[].previousVersionId` | string | 是 | 是 | 组件版本 | 上一正式版本 ID，首次为 null |
| `items[].manifest` | string | 是 | 否 | 组件版本 | 编码为 JSON 的有序 [ManifestEntry](common-schema.md#manifestentry) 数组 |
| `items[].draftId` | string | 是 | 否 | 组件版本 | 来源草稿 ID |
| `items[].summary` | string | 是 | 是 | 组件版本 | 发布摘要 |
| `items[].restoredFromVersionId` | string | 是 | 是 | 组件版本 | 恢复来源版本 ID |
| `items[].current` | boolean | 是 | 否 | 组件版本 | 是否当前生效 |
| `items[].createdAt` | string | 是 | 否 | 组件版本 | ISO 8601 UTC 创建时间 |

```json
{
  "items": [
    {
      "id": "CV2",
      "componentId": "C1",
      "versionNo": 2,
      "previousVersionId": "CV1",
      "manifest": "[{\"objectType\":\"COMPONENT\",\"objectId\":\"C1\",\"versionId\":\"OV2\"}]",
      "draftId": "D1",
      "summary": "修改C1",
      "restoredFromVersionId": null,
      "current": true,
      "createdAt": "2026-01-01T13:00:00Z"
    }
  ],
  "offset": 0,
  "limit": 20,
  "hasMore": false
}
```

`hasMore=true` 时以 `offset + limit` 查询下一页。遇到 `10100` 核对登记及页面身份，遇到 `10000` 核对请求与分页，遇到 `10110` 联系维护人员。

## publish_approved_draft

`POST /api/v1/knowledge/maintenance/drafts/publish`。在用户明确批准的范围内正式发布选定候选。发布和引用投影在同一事务完成，组件发布时同步交互基础表，并将草稿状态更新为 `PUBLISHED`。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `systemCode` | string | 是 | 否 | 项目登记 | 非空系统编码 |
| `projectCode` | string | 是 | 否 | 项目登记 | 非空项目编码 |
| `pagePath` | string | 是 | 否 | 页面登记 | 非空页面路径，精确匹配 |
| `componentId` | string | 是 | 否 | 注册表 | 页面内组件标识，非空 |
| `requestId` | string | 是 | 否 | 获批请求及草稿回读 | 与令牌绑定的组件候选请求编号一致 |
| `draftId` | string | 是 | 否 | 草稿提交响应或草稿清单 | 非空草稿 ID |
| `revision` | integer | 是 | 否 | 草稿回读 | 当前草稿修订号，1 至 2147483647 |
| `selectedChangeIds` | array&lt;string&gt; | 是 | 否 | 用户已批准的选择 | 元素为非空候选 ID，须包含于令牌绑定的候选且满足服务端依赖。首次基线可选空数组 |
| `confirmPublish` | boolean | 是 | 否 | 用户明确批准发布 | 显式传 true，桥接层校验后移除 |
| `approvalToken` | string | 是 | 否 | 覆盖或大产物校验响应 | 绑定页面、组件、请求编号及候选，桥接层校验后移除 |

```json
{
  "jsonrpc": "2.0",
  "id": 5,
  "method": "tools/call",
  "params": {
    "name": "publish_approved_draft",
    "arguments": {
      "systemCode": "S",
      "projectCode": "P",
      "pagePath": "src/pages/Report/index.tsx",
      "componentId": "MetricsStrip",
      "requestId": "example-coverage-plan-001",
      "draftId": "D1",
      "revision": 1,
      "selectedChangeIds": [
        "c-component"
      ],
      "confirmPublish": true,
      "approvalToken": "f1bdbd2b6c31b7eb59792497dbf47d63"
    }
  }
}
```

| 字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `draftId` | string | 是 | 否 | 后端 | 已发布草稿 ID |
| `baselineVersionId` | string | 是 | 是 | 后端 | 首次初始化时写入的基线版本 ID，增量发布为 null |
| `componentVersionId` | string | 是 | 是 | 后端 | 发布后正式组件版本 ID，通用后端对独立草稿可返回 null |
| `objectVersionIds` | object | 是 | 否 | 后端 | 发布结果对象清单，以 objectType:objectId 为键，值为对象版本 ID |

```json
{
  "draftId": "D1",
  "baselineVersionId": null,
  "componentVersionId": "CV2",
  "objectVersionIds": {
    "COMPONENT:C1": "OV2"
  }
}
```

调用前回读 `draftId`，核对草稿身份、`requestId`、修订与实际候选，再核对正式基准。令牌在桥接层收到成功业务响应后按 `(componentId, draftId)` 消费，同批其他组件可继续使用。成功后回读草稿的 `publishResult` 和组件的 `currentVersionId`。超时、响应不明或令牌已消费时，先回读确认是否已发布。令牌失效时重新校验并重新取得批准。遇到 `10102`、`10103` 或 `10111` 时回读草稿、基准或待审列表，重新核对并取得批准。遇到 `10104`、`10105` 或 `10106` 时检查引用与批准的选择。遇到 `10100`、`10107` 或 `10110` 时检查草稿归属、状态及服务开关。

## discard_knowledge_draft

`POST /api/v1/knowledge/maintenance/drafts/discard`。将指定待确认草稿标记为 `DISCARDED`，修订号加一，正式版本保持原值。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `systemCode` | string | 是 | 否 | 项目登记 | 非空系统编码 |
| `projectCode` | string | 是 | 否 | 项目登记 | 非空项目编码 |
| `draftId` | string | 是 | 否 | 草稿提交响应或草稿清单 | 非空草稿 ID |
| `revision` | integer | 是 | 否 | 草稿回读 | 当前草稿修订号，1 至 2147483647 |
| `confirmDiscard` | boolean | 是 | 否 | 用户明确确认丢弃 | 显式传 true，桥接层校验后移除 |

```json
{
  "jsonrpc": "2.0",
  "id": 6,
  "method": "tools/call",
  "params": {
    "name": "discard_knowledge_draft",
    "arguments": {
      "systemCode": "S",
      "projectCode": "P",
      "draftId": "D2",
      "revision": 1,
      "confirmDiscard": true
    }
  }
}
```

| 字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| 解码对象 | Draft | 是 | 否 | 后端 | 完整 [Draft](common-schema.md#draft)，status 为 DISCARDED，revision 为新修订 |

成功响应中的关闭状态和修订字段节选。

```json
{
  "id": "D2",
  "status": "DISCARDED",
  "revision": 2
}
```

`10100` 时核对草稿 ID 及系统项目范围。`10102` 时回读最新草稿，内容或修订变化时重新确认。`10107` 时回读已关闭草稿以确认最终状态。`10110` 时联系维护人员。响应不明时先回读，确认草稿状态与修订后再决定是否重试。
