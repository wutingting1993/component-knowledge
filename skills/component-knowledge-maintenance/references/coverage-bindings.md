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

已知持久化 ID 时可以用 `read_legacy_record`，传 `keys: {"id":"实际页面 ID"}`。收到 `10000` 先核对列名、过滤对象和主键。确认参数仍失败时登记状态记为待核对，继续本地取证。旧路由记录须先按原迁移流程核实。

- **知识库已登记**：复用现有页面。
- **原先按路由登记**：源文件路径查不到且确认同一页面已有路由记录时，先报告旧记录和目标路径，待确认迁移后继续，避免重复登记。
- **首次纳管**：脚本已定位前端注册表内的页面，且精确查询成功确认知识库尚无该页面或其旧路由记录时，立即调用 MCP `register_page`，无需单独审批。使用快照身份和构建快照时的前端项目根目录绝对路径 `frontendRoot`。使用成功响应中的持久化页面详情继续知识整理。知识草稿仍按草稿流程审批。
- **查询或登记暂时失败**：记录页面登记待办并继续本地取证。查询失败无法确认首次纳管。登记结果不明时按相同业务键回读后再决定是否重试。
- **MCP 返回 `10100` 或 `10000`**：`10100` 时用快照身份核对已成功的查询记录，有矛盾时记录缺口；`10000` 时核对本次调用的必填字段、类型和白名单，有具体修正依据后重试。

[登记工具契约](contracts/register-page.md)

## 批量登记组件

成功确认页面登记后，用快照的 `systemCode`、`projectCode`、`pagePath` 和原始定位输出的 `registryPath`、`frontendRoot`，在核实有序接口清单后调用一次 [register_page_components](contracts/register-page-components.md)。桥接层从注册表读取全部组件的 ID、名称及描述，服务补齐缺失的身份和空白登记字段，返回正式 ID 和持久化详情。传本轮 `reviewRunId` 及以本轮目标组件为键的 `baselineInterfaces`，只为这些组件生成可提交基准。将登记和组件基准快照保存到产物目录，使用返回的快照 ID 及提交路径。映射键与定位快照不一致时，重新生成快照并核对范围后继续。

组件候选使用新登记后的基准；交互归属和联动目标用映射中的正式 ID。获取不到映射时保留本地取证，标记依赖身份的候选，待服务恢复后重试同一页面的批量登记。知识草稿继续走审批流程。

## 构建快照

脚本先在项目内查找 `components.registry.json`，再按页面目录名或入口文件名筛选有注册表关联的入口。优先使用页面入口同目录的注册表。注册表在页面子目录时，须有注册组件的源码路径指向该页面目录。多个候选时用 `--page-source` 或 `--registry` 消歧，显式指定的文件仍须满足关联校验。按实际装配填写 `assemblyParents`，直属页面填 `page`，共享组件可填多个父级。

从技能目录运行只读脚本。每次处理一页。

```sh
python3 build_registry_snapshot.py "$frontend_root" "$page_name" --output "$knowledge_dir/registry.json"
```

`knowledge_dir` 按[产物目录](review-checkpoints.md#产物目录)设置。指定组件时传 `--component-id "$component_id"`。页面或组件未在前端注册表中定位成功时，停止该目标的整理。`--verified` 只允许补录已注册组件的字段。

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

用本地 `extract_review_clues.py --prepare` 从有效的 `registrySnapshot` 生成盘点范围。小范围也可将快照传给 `knowledge_coverage_scope`。整页用 `root=page`，子树用 `root=<组件 ID>`。coveragePlan 包含页面身份、范围和原始快照；`coverageDigest` 是该计划的 SHA-256 摘要。仅兼容旧调用：未传 `registrySnapshot` 给 MCP 工具时必须显式设置 `KNOWLEDGE_PAGE_BINDINGS`。

知识读取和草稿提交依赖实现知识维护契约的服务，由 MCP 运行环境配置 `KNOWLEDGE_API_BASE`。
