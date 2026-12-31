# 会话组件快照

## 确认页面身份

先运行 `build_registry_snapshot.py`，以 `components.registry.json` 确认页面和组件范围，从输出的 `registrySnapshot.pageIdentity` 原样取三项身份。`registryPath` 是本次定位使用的注册表相对路径，仅用于本地核对。

| `PAGE` 查询字段 | 快照和 MCP 字段 | 脚本来源 |
| --- | --- | --- |
| `system_code` | `systemCode` | 运行配置的 `KNOWLEDGE_SYSTEM_CODE` |
| `project_code` | `projectCode` | 同一运行配置的 `KNOWLEDGE_PROJECT_CODE` |
| `page_path` | `pagePath` | 实体页面入口相对前端项目根目录的路径，保留大小写和扩展名 |

默认在项目内定位 `env_control.js` 或 `env_grey_control.js`。多个配置或入口候选时，核对当前环境及页面装配，再用 `--config`、`--page-source` 指定实际文件。路由用于定位入口。配置缺字段、无法静态解析或页面入口无法确定时，按 `gaps` 修正输入并重跑。查询和提交只使用成功生成的快照身份。

## 页面登记

用 `list_legacy_records` 按三项业务键精确查询。将示例值替换为快照中的三项身份值。

```json
{"entity":"PAGE","filters":{"system_code":"S","project_code":"P","page_path":"src/pages/Report/index.tsx"}}
```

已知持久化 ID 时可以用 `read_legacy_record`，传 `keys: {"id":"实际页面 ID"}`。收到 `10000` 时按工具分别核对主键或实体列名。发现确切参数问题后修正并重试一次；仍失败时记录失败工具、业务码和影响范围，继续本地取证。旧路由记录须先按原迁移流程核实。

- **知识库已登记**：复用现有页面。
- **原先按路由登记**：源文件路径查不到且确认同一页面已有路由记录时，先报告旧记录和目标路径，待确认迁移后继续，避免重复登记。
- **首次纳管**：脚本已定位前端注册表内的页面，且精确查询成功确认知识库尚无该页面或其旧路由记录时，立即调用 MCP `register_page`，无需单独审批。使用快照身份和构建快照时的前端项目根目录绝对路径 `frontendRoot`。使用成功响应中的持久化页面详情继续知识整理。知识草稿仍按草稿流程审批。
- **查询或登记暂时失败**：记录页面登记待办并继续本地取证。查询失败无法确认首次纳管。登记结果不明时按相同业务键回读后再决定是否重试。
- **MCP 返回 `10100` 或 `10000`**：`10100` 时用快照身份核对已成功的查询记录，有矛盾时记录缺口；`10000` 时核对本次调用的必填字段、类型和白名单，有具体修正依据后重试。

[登记工具契约](contracts/register-page.md)

## 批量登记组件

成功确认页面登记后，用快照的 `systemCode`、`projectCode`、`pagePath`、`registryPath` 和构建快照时的 `frontendRoot` 调用 [register_page_components](contracts/register-page-components.md)。先核对当前会话暴露的工具输入声明，或同一连接的 `tools/list`，并将结果记入总账。技能目录中的声明只能说明本地脚本版本。

支持发送 MCP 协议消息时，在已经初始化的同一连接查看工具声明。

```json
{
  "jsonrpc": "2.0",
  "id": 11,
  "method": "tools/list",
  "params": {}
}
```

- 当前登记工具同时支持 `baselineInterfaces` 和 `reviewRunId` 时，一次调用登记整页组件，只为已核实有序接口清单的目标组件请求基准。使用返回的正式 ID、快照 ID 和提交路径。
- 当前工具缺少其中任一字段时，先用已声明的五项身份及定位参数登记整页组件并保存正式 ID，再对本轮目标分别调用 [read_component_knowledge](contracts/read-component-knowledge.md)，沿用完全相同的页面身份和已核实的有序接口清单。读取支持 `reviewRunId` 时使用本轮标识；只支持完整响应时，将成功响应依照 [contexts.json](review-checkpoints.md#1-生成和校验本地盘点) 的正文格式保存。如果缺失安全读取完整基准所需的能力，标记该组件的提交受阻。
- 若登记请求在客户端入参检查阶段被拒绝并确认未发出，按实际声明改正。有执行结果不明时，先核对登记状态再决定是否重试。组件映射与定位快照不一致时，重新核对范围。

以下为单独读取目标基准的完整 MCP 请求示例。将身份、接口清单和本轮标识换成本轮核实值。仅在读取工具声明支持有界读取时传 `reviewRunId`。

```json
{
  "jsonrpc": "2.0",
  "id": 12,
  "method": "tools/call",
  "params": {
    "name": "read_component_knowledge",
    "arguments": {
      "systemCode": "S",
      "projectCode": "P",
      "pagePath": "src/pages/Report/index.tsx",
      "componentId": "FilterBar",
      "interfaces": [
        {"method": "GET", "address": "/api/tech-ops/filters"}
      ],
      "reviewRunId": "run-report"
    }
  }
}
```

组件候选使用新登记后的基准；交互归属和联动目标用映射中的正式 ID。获取不到映射时保留本地取证，标记依赖身份的候选，待服务恢复后重试同一页面的批量登记。知识草稿继续走审批流程。

## 构建快照

脚本先在项目内查找 `components.registry.json`，再按页面目录名或入口文件名筛选有注册表关联的入口。优先使用页面入口同目录的注册表。注册表在页面子目录时，须有注册组件的源码路径指向该页面目录。多个候选时用 `--page-source` 或 `--registry` 消歧，显式指定的文件仍须满足关联校验。按实际装配填写 `assemblyParents`，直属页面填 `page`，共享组件可填多个父级。

使用技能目录下 `script/` 中的只读脚本。变量在[完整命令示例](review-checkpoints.md#1-生成和校验本地盘点)中定义。每次处理一页。

```sh
python3 "${skill_root}/script/build_registry_snapshot.py" \
  "${frontend_root}" "${page_name}" \
  --output "${knowledge_dir}/registry.json"
```

`knowledge_dir` 按[产物目录](review-checkpoints.md#产物目录)设置。指定组件时传 `--component-id "${component_id}"`。页面或组件未在前端注册表中定位成功时，停止该目标的整理。`--verified` 只允许补录已注册组件的字段。

配置使用 `window.__env__ = { KNOWLEDGE_SYSTEM_CODE: 'LQ13.03', KNOWLEDGE_PROJECT_CODE: 'report', KNOWLEDGE_SERVICE_CODE: 'report', }`。运行时对象可以使用注释、未加引号的字段、单引号字符串和尾逗号。脚本静态读取，遇到动态表达式时报告缺口。有效的 `KNOWLEDGE_SERVICE_CODE` 在输出顶层映射为 `serviceCode`。结合请求封装核对 `interfaces[].address`。组件源码路径失效时按文件名查找，`index` 入口同时匹配组件目录名。用 `--verified` 按组件 ID 补录已核实的 `source` 或 `assemblyParents`。

每份 `registrySnapshot` 包含页面身份和已确认的组件。可选的 `apiDependencies` 是对象数组，每项包含 `role`（`direct` 或 `upstream`）和非空 `apiId`。注册表的 `inherited` 表示通过上游组件获得数据，生成快照时转为 `upstream`。下面的依赖会在盘点范围的 `requiredItems` 中生成 `direct:search`。

```json
{
  "pageIdentity": {"systemCode": "S", "projectCode": "P", "pagePath": "src/pages/Report/index.tsx"},
  "components": {
    "MetricsStrip": {
      "id": "MetricsStrip",
      "name": "核心指标总览",
      "source": "src/pages/Report/components/MetricsStrip/index.tsx",
      "assemblyParents": ["page"],
      "apiDependencies": [{"role": "direct", "apiId": "search"}]
    }
  }
}
```

## 生成盘点范围

用本地 `extract_review_clues.py --prepare` 从有效的 `registrySnapshot` 生成盘点范围。小范围也可将快照传给 `knowledge_coverage_scope`。整页用 `root=page`，子树用 `root=<组件 ID>`。coveragePlan 包含页面身份、范围和原始快照；`coverageDigest` 是该计划的 SHA-256 摘要。调用 `knowledge_coverage_scope` 时也可传 `frontendRoot` 代替快照，按页面入口动态读取注册表。盘点计划仍须保存原始快照。

知识读取和草稿提交依赖实现知识维护契约的服务，由 MCP 运行环境配置 `KNOWLEDGE_API_BASE`。
