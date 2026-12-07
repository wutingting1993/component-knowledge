# register_page

后端 POST `/api/v1/knowledge/maintenance/register`。

## 用途

新项目首次纳管时，幂等登记系统项目、服务与页面身份。项目、服务或页面已存在时不重复建立，返回持久化身份。登记成功后即可按常规流程调用 `read_component_knowledge` 读取组件基准。

## 请求

必填非空字符串：systemCode（系统编码）、projectCode（项目编码）、pagePath（页面入口文件相对前端项目根目录的路径）、frontendRoot（MCP 进程可访问的前端项目根目录绝对路径）。
可选字符串：serviceCode（服务标识，缺省空字符串，用于服务登记）、serviceType（FRONTEND/BACKEND，缺省 BACKEND）、localPath（本地代码目录）、pageName（页面名称）、pageDescription（页面业务功能描述）。

三项页面身份取自 [快照脚本](../coverage-bindings.md#确认页面身份) 输出的 `registrySnapshot.pageIdentity`。桥接脚本用 `frontendRoot` 校验 `pagePath` 指向项目内实际存在的文件，校验失败时停止登记。`frontendRoot` 仅用于本地校验。

```json
{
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
```

## 响应

成功返回：

```json
{
  "projectId": "CUuid-1",
  "pageId": "CUuid-2",
  "serviceId": "CUuid-3"
}
```

projectId、pageId、serviceId 均为持久化主键；重复调用同一 systemCode/projectCode/pagePath 时返回相同主键（幂等，不重建）。失败时返回业务错误码，见下表。

## 业务错误码

| code | 标识 | 含义 |
| --- | --- | --- |
| 10000 | VALIDATION_ERROR | 参数校验失败 |
| 10110 | KNOWLEDGE_DISABLED | 维护功能尚未启用 |
| 99999 | UNKNOWN_ERROR | 未知异常 |

## 技能接入

定位时先查询页面身份。确认尚未登记且获得明确授权后调用本工具，回读后再读取存量。登记不创建组件，组件仍按首次登记流程（`submit_initial_knowledge_draft`）建立。
