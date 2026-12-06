# 会话组件快照

## 确认页面身份

- 从 `public/env_control.js` 或 `public/env_grey_control.js` 核对系统、项目和业务服务配置。结合请求封装核对当前环境及 `interfaces[].address`，记录配置和调用位置。配置使用脚本无法静态解析的 JavaScript 时，以已核实的 `--system-code` 和 `--project-code` 补录身份。
- 从 `src/routes.tsx` 定位实际入口文件。`pagePath` 使用相对前端项目根目录的源文件路径，保留目录、大小写和扩展名，例如 `src/pages/Report/index.tsx`。路由 URL 只用于定位入口。

## 页面登记

用 `list_legacy_records` 查询 `PAGE`，按 `system_code`、`project_code`、`page_path` 精确匹配。

- **已登记**：复用现有页面。
- **原先按路由登记**：源文件路径查不到且确认同一页面已有路由记录时，先报告旧记录和目标路径，待确认迁移后继续，避免重复登记。
- **未登记**：核实名称和路径，获明确授权后用 `register_page` 登记并回读。服务不可用时继续本地取证，把页面登记记为待办。

[登记工具契约](contracts/register-page.md)

## 构建快照

逐页查找 `components.registry.json`，按页面下的 `other/metadata/`、`other/dev/`、页面目录顺序使用首个现有注册表。提取组件 ID、名称、源码位置和接口依赖线索。按实际装配填写 `assemblyParents`，直属页面填 `page`，共享组件可填多个父级。

从技能目录运行只读脚本。每次处理一页。

```sh
python3 build_registry_snapshot.py "$frontend_root" "$page_name"
```

脚本从现有的 `src/pages/<PageName>/index.tsx` 生成 `pagePath`。配置支持静态 JSON 对象、JSON 对象赋值及默认导出。检查输出的 `gaps`，用会话、配置、源码和 MCP 只读结果核实缺项。用 `--system-code`、`--project-code` 补录编码，用 `--verified` 按组件 ID 补录 `source` 或 `assemblyParents`。

每份 `registrySnapshot` 包含页面身份和已确认的组件。可选的 `apiDependencies` 是对象数组，每项包含 `role`（`direct` 或 `upstream`）和非空 `apiId`。下面的依赖会在盘点范围的 `requiredItems` 中生成 `direct:search`。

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

将有效的 `registrySnapshot` 传给 `knowledge_coverage_scope`，并原样写入 `coveragePlan.registrySnapshot`。整页用 `root=page`，子树用 `root=<组件 ID>`。coveragePlan 包含页面身份、范围和快照；`coverageDigest` 是该计划的 SHA-256 摘要。仅兼容旧调用：在未传 `registrySnapshot` 时必须显式设置 `KNOWLEDGE_PAGE_BINDINGS`，不再读取用户目录下的默认绑定文件。

知识读取和草稿提交依赖实现知识维护契约的服务，由 MCP 运行环境配置 `KNOWLEDGE_API_BASE`。
