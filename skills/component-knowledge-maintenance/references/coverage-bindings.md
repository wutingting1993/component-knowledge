# 会话组件快照

## 确认页面身份

- 脚本在项目内按文件名定位 `env_control.js` 或 `env_grey_control.js`，其他文件名可通过 `--config` 指定。结合请求封装核对当前环境及 `interfaces[].address`。配置使用脚本无法静态解析的 JavaScript 时，以已核实的 `--system-code` 和 `--project-code` 补录身份。
- 脚本按页面目录名或入口文件名查找页面。多个候选时从项目路由或装配代码核对实际入口，再用 `--page-source` 指定。`pagePath` 保留入口的项目相对路径、大小写和扩展名。路由 URL 用于定位入口。

## 页面登记

用 `list_legacy_records` 查询 `PAGE`，按 `system_code`、`project_code`、`page_path` 精确匹配。

- **已登记**：复用现有页面。
- **原先按路由登记**：源文件路径查不到且确认同一页面已有路由记录时，先报告旧记录和目标路径，待确认迁移后继续，避免重复登记。
- **未登记**：获明确授权后，将快照的 `pagePath` 和构建快照时的前端项目根目录绝对路径 `frontendRoot` 传给 `register_page`。桥接脚本先校验该路径指向项目内的实际文件，再登记并回读。服务不可用时继续本地取证，把页面登记记为待办。

[登记工具契约](contracts/register-page.md)

## 构建快照

脚本在项目内查找 `components.registry.json`，优先核对页面目录下的注册表，再按候选登记的组件源码定位归属。仍有多个候选时，用 `--registry` 指定已核实的文件。按实际装配填写 `assemblyParents`，直属页面填 `page`，共享组件可填多个父级。

从技能目录运行只读脚本。每次处理一页。

```sh
python3 build_registry_snapshot.py "$frontend_root" "$page_name"
```

脚本使用发现的页面入口生成 `pagePath`。配置支持静态 JSON 对象、JSON 对象赋值及默认导出。组件源码路径失效时按文件名查找，`index` 入口同时匹配组件目录名。检查输出的 `gaps`，并用 `--verified` 按组件 ID 补录已核实的 `source` 或 `assemblyParents`。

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
