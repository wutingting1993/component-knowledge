# register_page_components

按页面注册表批量登记组件身份。页面须已登记。已有组件复用持久化 ID，新组件一次补齐。操作只写组件登记表，知识草稿仍经用户审批。

- MCP 调用使用 `tools/call`，工具名为 `register_page_components`。
- 桥接层校验入口和注册表的归属，从文件读取全部组件 ID，随后向 `POST /api/v1/knowledge/maintenance/components/register` 转发页面身份和 `componentIds`。`frontendRoot`、`registryPath` 和 `reviewRunId` 由桥接层消费。

## MCP 请求

| 字段 | 类型 | 必填 | 可空 | 来源或约束 |
| --- | --- | --- | --- | --- |
| `systemCode` | string | 是 | 否 | 取自 `registrySnapshot.pageIdentity` |
| `projectCode` | string | 是 | 否 | 取自 `registrySnapshot.pageIdentity` |
| `pagePath` | string | 是 | 否 | 取自 `registrySnapshot.pageIdentity`，实际页面入口相对路径 |
| `frontendRoot` | string | 是 | 否 | 构建快照使用的前端项目根目录绝对路径 |
| `registryPath` | string | 是 | 否 | 定位脚本返回的 `components.registry.json` 相对路径，须属于同一页面 |
| `reviewRunId` | string | 否 | 否 | 本轮任务标识，非空且最多 128 字符。传入时返回有界快照 |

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
      "reviewRunId": "run-report"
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

```json
{
  "componentDatabaseIds": {
    "FiltersBar": "component-db-1",
    "MetricsStrip": "component-db-2"
  }
}
```

## 失败与恢复

| 场景 | 恢复 |
| --- | --- |
| 路径、页面归属或注册表校验失败 | 重新运行定位脚本，核对页面入口和 `registryPath` |
| `10000` 输入有误 | 检查页面身份和注册表组件 ID |
| `10100` 页面未登记 | 先按同一快照身份完成页面登记并回读 |
| `10110` 知识维护未启用 | 保留取证检查点，服务启用后继续 |
| 响应不明或返回映射不完整 | 可重试同一页面的批量登记。完整映射返回后再组装依赖正式 ID 的候选 |
