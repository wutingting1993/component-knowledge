# register_page_components

按页面注册表批量登记组件身份。页面须已登记。新组件登记名称和描述，已有组件复用持久化 ID 并补齐空白名称和描述。已有非空值保留。可同时读取本轮目标组件的知识基准。写入仅涉及组件登记表，知识草稿仍经用户审批。

- MCP 调用使用 `tools/call`，工具名为 `register_page_components`。
- 桥接层校验入口和注册表的归属，从文件读取全部组件 ID、名称和描述，随后向 `POST /api/v1/knowledge/maintenance/components/register` 转发页面身份和 `components` 对象数组。名称依次取注册表条目的 `name`、`title`、`meta.title`，描述取 `description` 或 `meta.description`。缺失字段留空。`frontendRoot`、`registryPath` 和 `reviewRunId` 由桥接层消费。

## MCP 请求

| 字段 | 类型 | 必填 | 可空 | 来源或约束 |
| --- | --- | --- | --- | --- |
| `systemCode` | string | 是 | 否 | 取自 `registrySnapshot.pageIdentity` |
| `projectCode` | string | 是 | 否 | 取自 `registrySnapshot.pageIdentity` |
| `pagePath` | string | 是 | 否 | 取自 `registrySnapshot.pageIdentity`，实际页面入口相对路径 |
| `frontendRoot` | string | 是 | 否 | 构建快照使用的前端项目根目录绝对路径 |
| `registryPath` | string | 是 | 否 | 定位脚本返回的 `components.registry.json` 相对路径，须属于同一页面 |
| `reviewRunId` | string | 否 | 否 | 本轮任务标识，非空且最多 128 字符。传入时返回有界快照 |
| `baselineInterfaces` | object | 否 | 否 | 以本轮目标组件 ID 为键，值为有序接口定位项数组，每项包含非空 `method` 和 `address`。已核实无接口用 `[]`。提供此字段时必须同时提供 `reviewRunId` |

```json
{
  "jsonrpc": "2.0",
  "id": 24,
  "method": "tools/call",
  "params": {
    "name": "register_page_components",
    "arguments": {
      "systemCode": "S",
      "projectCode": "P",
      "pagePath": "src/pages/Report/index.tsx",
      "frontendRoot": "/opt/code/report-web",
      "registryPath": "src/pages/Report/components.registry.json",
      "reviewRunId": "run-report",
      "baselineInterfaces": {"MetricsStrip": [{"method": "GET", "address": "/report/metrics"}]}
    }
  }
}
```

## MCP 解码响应

省略 `reviewRunId` 时直接返回下表内容。传入时返回[有界快照](bounded-read.md)，映射保存于 `artifactPath` 指向文件的 `data` 对象中。

| 字段 | 类型 | 可空 | 含义 |
| --- | --- | --- | --- |
| `componentDatabaseIds` | object | 否 | 按页面内组件 ID 索引的正式数据库 ID 映射 |
| `componentDatabaseIds.{componentId}` | string | 否 | 对应组件的实际持久化数据库 ID，重复登记返回同一值 |

绑定每个组件的详情和快照时读取外层快照文件的 `data`。

| 字段 | 类型 | 可空 | 含义 |
| --- | --- | --- | --- |
| `components` | object | 否 | 以页面内组件标识索引持久化详情，每项含 `id`、`pageId`、`componentId`（string）、`name`、`description`（string 或 null）及 `reused`（boolean） |
| `baselines` | object | 否 | 以目标组件标识索引基准描述，省略目标时为 `{}`。每个描述包含对应的 `snapshotId`、`artifactPath` 和 `submissionPath`，可直接用于 [有界读取和提交](bounded-read.md) |

```json
{
  "componentDatabaseIds": {"MetricsStrip": "component-db-2"},
  "components": {"MetricsStrip": {"id":"component-db-2","pageId":"page-1","componentId":"MetricsStrip","name":null,"description":null,"reused":false}},
  "baselines": {"MetricsStrip": {"snapshotId":"0123456789abcdef0123456789abcdef","artifactPath":"/tmp/knowledge/base.json","submissionPath":"/tmp/knowledge/base.submission.json"}}
}
```

## 失败与恢复

| 场景 | 恢复 |
| --- | --- |
| 路径、页面归属或注册表校验失败 | 重新运行定位脚本，核对页面入口和 `registryPath` |
| `10000` 输入有误 | 检查页面身份、注册表组件 ID 及有序接口清单 |
| `10100` 页面未登记 | 先按同一快照身份完成页面登记 |
| `10110` 知识维护未启用 | 保留取证检查点，服务启用后继续 |
| 响应不明或返回映射不完整 | 可重试同一页面的批量登记。完整映射返回后再组装依赖正式 ID 的候选 |
