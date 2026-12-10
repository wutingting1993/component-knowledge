# register_page

首次纳管时按业务键幂等补齐项目、服务和页面。用前端 `components.registry.json` 定位页面，按快照身份查询 `PAGE`。确认确为首次纳管后立即调用，页面注册无需单独审批。直接使用成功响应中的持久化页面详情。核对有序接口清单后，使用 [register_page_components](register-page-components.md) 一次登记页面组件并获取目标组件基准。知识草稿沿用原审批流程。

- MCP 调用使用 `tools/call`，工具名为 `register_page`。
- 桥接层用 `frontendRoot` 核对实际入口文件，移除该字段后 HTTP POST `/api/v1/knowledge/maintenance/register`。

## MCP 请求

| 字段 | 类型 | 必填 | 可空 | 来源或约束 |
| --- | --- | --- | --- | --- |
| `systemCode` | string | 是 | 否 | 非空系统编码，取自 `registrySnapshot.pageIdentity` |
| `projectCode` | string | 是 | 否 | 非空项目编码，取自 `registrySnapshot.pageIdentity` |
| `pagePath` | string | 是 | 否 | 取自 `registrySnapshot.pageIdentity`，使用前端项目内实际可访问文件的相对路径 |
| `frontendRoot` | string | 是 | 否 | 构建快照使用的前端根目录绝对路径，须可由 MCP 进程访问 |
| `serviceCode` | string | 否 | 否 | 已核对的服务标识。省略时后端使用空字符串 |
| `serviceType` | string | 否 | 否 | 业务取值 `FRONTEND` 或 `BACKEND`，省略时后端使用 `BACKEND` |
| `localPath` | string | 否 | 否 | 服务本地代码目录 |
| `pageName` | string | 否 | 否 | 页面名称 |
| `pageDescription` | string | 否 | 否 | 页面业务功能描述 |

页面身份的提取方式见[会话组件快照](../coverage-bindings.md#确认页面身份)。提供可选字段时使用非空字符串，缺少信息时省略。文件路径须指向真实项目入口，桥接层拒绝越界路径和指向不同实际路径的别名。

## MCP 调用示例

```json
{
  "jsonrpc": "2.0",
  "id": 22,
  "method": "tools/call",
  "params": {
    "name": "register_page",
    "arguments": {
      "systemCode": "S",
      "projectCode": "P",
      "pagePath": "src/pages/Report/index.tsx",
      "frontendRoot": "/opt/code/report-web",
      "serviceCode": "report-app",
      "serviceType": "BACKEND",
      "localPath": "/opt/code/report",
      "pageName": "报表页",
      "pageDescription": "任务指标展示"
    }
  }
}
```

## MCP 解码响应

按 [MCP 响应信封](common-schema.md#mcp-响应信封)解码 `content[0].text`。

| 字段 | 类型 | 可空 | 含义 |
| --- | --- | --- | --- |
| `projectId` | string | 否 | 实际持久化项目 ID |
| `pageId` | string | 否 | 实际持久化页面 ID |
| `serviceId` | string | 否 | 实际持久化服务 ID |
| `project` | object | 否 | 持久化项目，含 `id`、`systemCode`、`projectCode`（string）及 `reused`（boolean） |
| `service` | object | 否 | 持久化服务，含与项目相同的字段，以及 `serviceCode`、`serviceType`（string）、`localPath`（string 或 null） |
| `page` | object | 否 | 持久化页面，含与项目相同的字段，以及 `pagePath`（string）、`name`、`description`（string 或 null） |

项目、服务、页面各有自己的 `reused`。本次插入返回 false，命中已有记录返回 true，详情取落库值。

```json
{
  "projectId": "project-1",
  "pageId": "page-1",
  "serviceId": "service-1",
  "project": {"id":"project-1","systemCode":"S","projectCode":"P","reused":true},
  "service": {"id":"service-1","systemCode":"S","projectCode":"P","serviceCode":"","serviceType":"BACKEND","localPath":null,"reused":true},
  "page": {"id":"page-1","systemCode":"S","projectCode":"P","pagePath":"src/pages/Report/index.tsx","name":"报表页","description":null,"reused":false}
}
```

## 失败与恢复

| 场景 | 恢复 |
| --- | --- |
| MCP 路径校验失败 | 用快照重新核对前端根目录和实际入口相对路径 |
| `10000` 参数校验失败 | 核对页面身份、参数类型及必填字段，修正后重试 |
| `10110` 知识维护尚未启用 | 记录登记待办，服务启用后重新查询页面 |
| 连接、超时或 `99999` | 先按页面业务键回读，再根据当前登记状态决定是否重试 |

错误信封及其他服务错误见[通用错误码](common-schema.md#业务错误码)。
