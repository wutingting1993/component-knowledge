# 基础表工具

成功示例为 [MCP 文本内容解码后](common-schema.md#mcp-响应信封)的值。路径使用 `POST /api/v1/knowledge/maintenance/legacy` 下的对应端点，业务失败以 MCP 工具错误携带[业务码](common-schema.md#业务错误码)。

写工具要求用户明确授权和桥接进程的 `KNOWLEDGE_MCP_ENABLE_ADMIN_WRITES` 开关（`true`、`1` 或 `yes`）。`COMPONENT_INTERACTION` 与 `COMPONENT_RELATION` 可查询，写入由正式发布流程管理。

## read_legacy_record

`POST /api/v1/knowledge/maintenance/legacy/get`。按单行主键读取基础表记录。

服务返回 `10000` 时，桥接错误包含工具名、业务码及主键和键名的核对提示。按已取得的持久化 ID 查询，使用业务键时调用列表工具。请求失败时保留待核对状态。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `entity` | string | 是 | 否 | 实体白名单 | 使用[实体枚举](#实体及列)，区分大小写 |
| `keys` | object | 是 | 否 | 基础表行 | 按主键查找，使用实体对应的允许列 |

### keys

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `keys.id` | string | 是 | 否 | 基础表行 | 非空主键，额外列即使合法也不参与匹配 |

```json
{
  "jsonrpc": "2.0",
  "id": 7,
  "method": "tools/call",
  "params": {
    "name": "read_legacy_record",
    "arguments": {
      "entity": "PAGE",
      "keys": {
        "id": "page-1"
      }
    }
  }
}
```

| 字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| 解码对象 | object | 是 | 否 | 对应实体 | 键为数据库列名。逐列类型见[实体及列](#实体及列) |

```json
{
  "id": "page-1",
  "system_code": "S",
  "project_code": "P",
  "page_path": "src/pages/Report/index.tsx",
  "name": "报表"
}
```

遇到 `10100` 核对主键，必要时先按已知业务列列表查询。遇到 `10000` 核对实体、列名与主键。

## list_legacy_records

`POST /api/v1/knowledge/maintenance/legacy/list`。按主键升序返回基础表行。列条件按等值比较并用 AND 组合。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `entity` | string | 是 | 否 | 实体白名单 | 使用[实体枚举](#实体及列)，区分大小写 |
| `filters` | object | 是 | 否 | 调用方 | 键为白名单列名，值使用对应列类型，null 值忽略。全表查询显式传空对象 |
| `offset` | integer | 否 | 否 | 调用方 | 非负记录偏移，省略时为 0 |
| `limit` | integer | 否 | 否 | 调用方 | 每页 1 至 100 条，省略时为 20 |

无过滤条件时显式传 `filters: {}`。例如列出服务可传 `{"entity":"SERVICE","filters":{},"limit":50}`。

桥接层在请求前检查 `offset` 和 `limit` 的取值。服务返回 `10000` 时，桥接错误包含工具名、业务码及实体和列名的核对提示。成功返回空数组表示查询范围内无匹配行。

```json
{
  "jsonrpc": "2.0",
  "id": 8,
  "method": "tools/call",
  "params": {
    "name": "list_legacy_records",
    "arguments": {
      "entity": "PAGE",
      "filters": {
        "system_code": "S",
        "project_code": "P",
        "page_path": "src/pages/Report/index.tsx"
      },
      "offset": 0,
      "limit": 20
    }
  }
}
```

| 字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| 解码数组 | array&lt;object&gt; | 是 | 否 | 后端 | 本页数据，未命中时为空数组 |
| 数组元素 | object | 是 | 否 | 对应实体 | 键为数据库列名。逐列类型见[实体及列](#实体及列) |

```json
[
  {
    "id": "page-1",
    "system_code": "S",
    "project_code": "P",
    "page_path": "src/pages/Report/index.tsx",
    "name": "报表"
  }
]
```

每批少于 `limit` 条时已到末尾。满页时用 `offset + limit` 继续查询。遇到 `10000` 核对过滤对象、列名和分页范围。

## upsert_legacy_record

`POST /api/v1/knowledge/maintenance/legacy/upsert`。插入一行，发生主键或唯一键冲突时更新非主键列。数据库写入覆盖全部非主键列，省略可空列会写入 NULL。更新前先读回现有行，保留仍需存储的列并提供写入必需列。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `entity` | string | 是 | 否 | 实体白名单 | 使用[实体枚举](#实体及列)，区分大小写 |
| `row` | object | 是 | 否 | 获批写入内容 | 按实体提供完整行所需列，见[实体及列](#实体及列) |
| `confirmWrite` | boolean | 是 | 否 | 用户明确授权 | 显式传 true，桥接层校验后移除 |

### row

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `row.id` | string | 否 | 是 | 已有行或服务端生成 | 提供主键时使用该值。缺失、null 或空白时服务端生成 |

```json
{
  "jsonrpc": "2.0",
  "id": 9,
  "method": "tools/call",
  "params": {
    "name": "upsert_legacy_record",
    "arguments": {
      "entity": "PAGE",
      "row": {
        "id": "page-1",
        "system_code": "S",
        "project_code": "P",
        "page_path": "src/pages/Report/index.tsx",
        "name": "报表"
      },
      "confirmWrite": true
    }
  }
}
```

| 字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| 解码对象 | object | 是 | 否 | 后端 | 回显经归一化的请求列及传入或生成的 id。逐列类型见[实体及列](#实体及列) |

```json
{
  "id": "page-1",
  "system_code": "S",
  "project_code": "P",
  "page_path": "src/pages/Report/index.tsx",
  "name": "报表"
}
```

唯一业务键冲突时数据库可保留已有主键，回显的 `id` 是本次请求的主键，须按唯一业务键查询核实。桥接层拒绝管理开关关闭、确认值错误及版本链管理的实体。后端的 `10000` 表示请求形状或列名非法，`10109` 表示该实体由版本链管理。约束或持久化失败可能返回 `99999`，核对字段、唯一键和数据库日志。响应不明时先按主键或唯一业务键查询实际结果，再判断是否重试。

## delete_legacy_record

`POST /api/v1/knowledge/maintenance/legacy/delete`。按主键删除已授权的基础表行。

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `entity` | string | 是 | 否 | 实体白名单 | 使用[实体枚举](#实体及列)，区分大小写 |
| `keys` | object | 是 | 否 | 基础表行 | 按主键查找，使用实体对应的允许列 |
| `confirmWrite` | boolean | 是 | 否 | 用户明确授权 | 显式传 true，桥接层校验后移除 |

### keys

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `keys.id` | string | 是 | 否 | 基础表行 | 非空主键，额外列即使合法也不参与匹配 |

```json
{
  "jsonrpc": "2.0",
  "id": 10,
  "method": "tools/call",
  "params": {
    "name": "delete_legacy_record",
    "arguments": {
      "entity": "PAGE",
      "keys": {
        "id": "page-1"
      },
      "confirmWrite": true
    }
  }
}
```

| 字段 | 类型 | 必有 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `affected` | integer | 是 | 否 | 数据库 | 删除行数，1 为已删除，0 为该主键无记录 |

```json
{
  "affected": 1
}
```

管理开关关闭、确认值错误及版本链管理的实体会被桥接层拒绝。遇到 `10000` 核对实体、主键与列名，遇到 `10109` 应按版本发布流程处理。响应不明时先按主键查证，`10100` 表示该行已经不存在。

## 实体及列

以下逐列约束来自实体白名单及数据库定义。列名区分大小写，所有实体的主键均为 `id`。列的必填性按 `row` 写入时数据库列约束记录，仅查询实体的列表用于说明存储结构。空值指数据库列可空，读取行可能省略数据库 NULL 对应的键。写工具回显传入的非空列和主键，布尔入参由服务转换为 1 或 0，整数列建议直接传整数。

### PROJECT

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_project | 主键由CUuid生成，最多 64 字符 |
| `system_code` | string | 是 | 否 | knowledge_project | 系统编号，最多 64 字符 |
| `project_code` | string | 是 | 否 | knowledge_project | 项目号，最多 64 字符 |

### SERVICE

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_service | 主键由CUuid生成，最多 64 字符 |
| `system_code` | string | 是 | 否 | knowledge_service | 系统编号，最多 64 字符 |
| `project_code` | string | 是 | 否 | knowledge_service | 项目号，最多 64 字符 |
| `service_code` | string | 是 | 否 | knowledge_service | 服务标识，最多 64 字符 |
| `service_type` | string | 是 | 否 | knowledge_service | 代码类型FRONTEND前端BACKEND后端，最多 16 字符 |
| `local_path` | string | 否 | 是 | knowledge_service | 本地代码目录，最多 1024 字符 |

### PAGE

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_page | 主键由CUuid生成，最多 64 字符 |
| `system_code` | string | 是 | 否 | knowledge_page | 系统编号，最多 64 字符 |
| `project_code` | string | 是 | 否 | knowledge_page | 项目号，最多 64 字符 |
| `page_path` | string | 是 | 否 | knowledge_page | 页面路径，最多 255 字符 |
| `name` | string | 否 | 是 | knowledge_page | 页面名称，最多 255 字符 |
| `description` | string | 否 | 是 | knowledge_page | 业务功能描述 |

### COMPONENT

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_component | 主键由CUuid生成，最多 64 字符 |
| `page_id` | string | 是 | 否 | knowledge_component | 页面编号，最多 64 字符 |
| `component_id` | string | 是 | 否 | knowledge_component | 页面内组件标识，最多 128 字符 |
| `name` | string | 否 | 是 | knowledge_component | 组件名称，最多 255 字符 |
| `description` | string | 否 | 是 | knowledge_component | 业务功能描述 |

### FLOW

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_flow | 主键由CUuid生成，最多 64 字符 |
| `system_code` | string | 是 | 否 | knowledge_flow | 系统编号，最多 64 字符 |
| `project_code` | string | 是 | 否 | knowledge_flow | 项目号，最多 64 字符 |
| `name` | string | 是 | 否 | knowledge_flow | 流程名称，最多 255 字符 |

### PAGE_FLOW

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_page_flow | 主键由CUuid生成，最多 64 字符 |
| `page_id` | string | 是 | 否 | knowledge_page_flow | 页面编号，最多 64 字符 |
| `flow_id` | string | 是 | 否 | knowledge_page_flow | 流程编号，最多 64 字符 |

### INTERFACE

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_interface | 主键由CUuid生成，最多 64 字符 |
| `service_id` | string | 是 | 否 | knowledge_interface | 服务编号，最多 64 字符 |
| `method` | string | 是 | 否 | knowledge_interface | HTTP方法大写，最多 16 字符 |
| `path` | string | 是 | 否 | knowledge_interface | 实际接口路径或整段参数模板，最多 255 字符 |
| `name` | string | 否 | 是 | knowledge_interface | 接口名称，最多 255 字符 |
| `description` | string | 否 | 是 | knowledge_interface | 接口用途 |
| `request_content_type` | string | 否 | 是 | knowledge_interface | 请求媒体类型，最多 128 字符 |
| `response_content_type` | string | 否 | 是 | knowledge_interface | 响应媒体类型，最多 128 字符 |

### ENTRY

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_entry | 主键由CUuid生成，最多 64 字符 |
| `system_code` | string | 是 | 否 | knowledge_entry | 系统编号，最多 64 字符 |
| `project_code` | string | 是 | 否 | knowledge_entry | 项目号，最多 64 字符 |
| `kind` | string | 是 | 否 | knowledge_entry | 知识类别，最多 32 字符 |
| `content` | string | 是 | 否 | knowledge_entry | 知识正文 |
| `source` | string | 否 | 是 | knowledge_entry | 知识来源 |
| `status` | string | 是 | 否 | knowledge_entry | CONFIRMED已确认PENDING待确认EXPIRED失效，最多 16 字符 |
| `title` | string | 否 | 是 | knowledge_entry | 知识标题，最多 255 字符 |
| `knowledge_type` | string | 否 | 是 | knowledge_entry | BUSINESS业务 TECHNICAL技术，最多 16 字符 |

### APPLICABILITY

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_applicability | 主键由CUuid生成，最多 64 字符 |
| `knowledge_id` | string | 是 | 否 | knowledge_applicability | 知识编号，最多 64 字符 |
| `target_type` | string | 是 | 否 | knowledge_applicability | COMPONENT PAGE FLOW INTERFACE，最多 16 字符 |
| `target_id` | string | 是 | 否 | knowledge_applicability | 关联对象主键，最多 64 字符 |
| `condition_text` | string | 否 | 是 | knowledge_applicability | 适用条件未知时为空 |
| `unconditional` | integer | 是 | 否 | knowledge_applicability | 是否明确无条件适用 |
| `exception_text` | string | 否 | 是 | knowledge_applicability | 明确例外及已知冲突依据 |
| `replaces_knowledge_id` | string | 否 | 是 | knowledge_applicability | 明确替代的知识编号，最多 64 字符 |

### INTERFACE_FIELD

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_interface_field | CUuid主键，最多 64 字符 |
| `interface_id` | string | 是 | 否 | knowledge_interface_field | 接口编号，最多 64 字符 |
| `direction` | string | 是 | 否 | knowledge_interface_field | REQUEST入参 RESPONSE出参，最多 16 字符 |
| `location` | string | 是 | 否 | knowledge_interface_field | 参数位置，最多 16 字符 |
| `parent_id` | string | 否 | 是 | knowledge_interface_field | 父字段编号，最多 64 字符 |
| `field_name` | string | 是 | 否 | knowledge_interface_field | 字段名称，最多 128 字符 |
| `field_path` | string | 是 | 否 | knowledge_interface_field | 完整字段路径，最多 255 字符 |
| `value_type` | string | 是 | 否 | knowledge_interface_field | 数据类型，最多 64 字符 |
| `item_type` | string | 否 | 是 | knowledge_interface_field | 数组元素类型，最多 64 字符 |
| `required_flag` | integer | 是 | 否 | knowledge_interface_field | 是否必须存在 |
| `nullable_flag` | integer | 是 | 否 | knowledge_interface_field | 是否允许空值 |
| `business_meaning` | string | 否 | 是 | knowledge_interface_field | 业务含义 |
| `technical_description` | string | 否 | 是 | knowledge_interface_field | 技术说明 |
| `validation_text` | string | 否 | 是 | knowledge_interface_field | 校验要求 |
| `sort_order` | integer | 是 | 否 | knowledge_interface_field | 排序序号 |

### INTERFACE_EXAMPLE

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_interface_example | CUuid主键，最多 64 字符 |
| `interface_id` | string | 是 | 否 | knowledge_interface_example | 接口编号，最多 64 字符 |
| `name` | string | 是 | 否 | knowledge_interface_example | 示例名称，最多 255 字符 |
| `description` | string | 是 | 否 | knowledge_interface_example | 示例来源及适用说明 |
| `request_body` | string | 是 | 否 | knowledge_interface_example | 合法JSON请求值 |
| `response_body` | string | 是 | 否 | knowledge_interface_example | 合法JSON响应值 |
| `sort_order` | integer | 是 | 否 | knowledge_interface_example | 排序序号 |

### INTERFACE_ERROR

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_interface_error | CUuid主键，最多 64 字符 |
| `interface_id` | string | 是 | 否 | knowledge_interface_error | 接口编号，最多 64 字符 |
| `code` | string | 是 | 否 | knowledge_interface_error | 业务错误码，最多 32 字符 |
| `http_status` | integer | 是 | 否 | knowledge_interface_error | HTTP状态 |
| `description` | string | 是 | 否 | knowledge_interface_error | 错误含义 |
| `trigger_condition` | string | 是 | 否 | knowledge_interface_error | 触发条件 |
| `sort_order` | integer | 是 | 否 | knowledge_interface_error | 排序序号 |

### COMPONENT_INTERACTION（发布链维护，仅查询）

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_component_interaction | 交互主键由CUuid生成，最多 64 字符 |
| `component_id` | string | 是 | 否 | knowledge_component_interaction | 所属组件knowledge_component数据库主键，最多 64 字符 |
| `action_name` | string | 是 | 否 | knowledge_component_interaction | 用户操作或组件触发行为名称，最多 255 字符 |
| `trigger_condition` | string | 否 | 是 | knowledge_component_interaction | 操作触发条件，空表示未登记条件而非无条件 |
| `provided_content` | string | 否 | 是 | knowledge_component_interaction | 传递给关联组件的业务内容 |
| `response_text` | string | 否 | 是 | knowledge_component_interaction | 当前组件自身的响应或界面变化 |
| `sort_order` | integer | 是 | 否 | knowledge_component_interaction | 所属组件内交互展示顺序 |

### COMPONENT_RELATION（发布链维护，仅查询）

| 字段 | 类型 | 必填 | 可空 | 来源 | 规则 |
|---|---|---|---|---|---|
| `id` | string | 否 | 否 | knowledge_component_relation | 联动关系主键由CUuid生成，最多 64 字符 |
| `interaction_id` | string | 是 | 否 | knowledge_component_relation | 来源交互knowledge_component_interaction主键，最多 64 字符 |
| `target_component_id` | string | 是 | 否 | knowledge_component_relation | 目标组件knowledge_component数据库主键，最多 64 字符 |
| `effect_text` | string | 是 | 否 | knowledge_component_relation | 操作对目标组件产生的具体影响 |
| `condition_text` | string | 否 | 是 | knowledge_component_relation | 本条联动的生效条件，空表示未登记条件 |
| `sort_order` | integer | 是 | 否 | knowledge_component_relation | 同一交互下目标联动展示顺序 |
