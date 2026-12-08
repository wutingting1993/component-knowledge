# 会话组件快照

## 确认页面身份

运行 `build_registry_snapshot.py`，从输出的 `registrySnapshot.pageIdentity` 原样取三项身份。

| `PAGE` 查询字段 | 快照和 MCP 字段 | 脚本来源 |
| --- | --- | --- |
| `system_code` | `systemCode` | 运行配置的 `KNOWLEDGE_SYSTEM_CODE` |
| `project_code` | `projectCode` | 同一运行配置的 `KNOWLEDGE_PROJECT_CODE` |
| `page_path` | `pagePath` | 实体页面入口相对前端项目根目录的路径，保留大小写和扩展名 |

默认在项目内定位 `env_control.js` 或 `env_grey_control.js`。多个配置或入口候选时，核对当前环境及页面装配，再用 `--config`、`--page-source` 指定实际文件。路由用于定位入口。配置缺字段、无法静态解析或页面入口无法确定时，按 `gaps` 修正输入并重跑。查询和提交只使用成功生成的快照身份。

## 页面登记

用 `list_legacy_records` 查询 `PAGE`，按上表映射精确匹配三项身份。

- **已登记**：复用现有页面。
- **原先按路由登记**：源文件路径查不到且确认同一页面已有路由记录时，先报告旧记录和目标路径，待确认迁移后继续，避免重复登记。
- **未登记**：获明确授权后，将快照的 `pagePath` 和构建快照时的前端项目根目录绝对路径 `frontendRoot` 传给 `register_page`。桥接脚本先校验该路径指向项目内的实际文件，再登记并回读。服务不可用时继续本地取证，把页面登记记为待办。
- **MCP 返回 `10100` 或 `10000`**：`10100` 时用快照身份核对已成功的查询记录，有矛盾时记录缺口；`10000` 时核对本次调用的必填字段、类型和白名单，有具体修正依据后重试。

[登记工具契约](contracts/register-page.md)

## 构建快照

脚本在项目内查找 `components.registry.json`，优先核对页面目录下的注册表，再按候选登记的组件源码定位归属。仍有多个候选时，用 `--registry` 指定已核实的文件。按实际装配填写 `assemblyParents`，直属页面填 `page`，共享组件可填多个父级。

从技能目录运行只读脚本。每次处理一页。

```sh
python3 build_registry_snapshot.py "$frontend_root" "$page_name"
```

配置使用 `window.__env__ = { KNOWLEDGE_SYSTEM_CODE: 'LQ13.03', KNOWLEDGE_PROJECT_CODE: 'report', KNOWLEDGE_SERVICE_CODE: 'report', }`。运行时对象可以使用注释、未加引号的字段、单引号字符串和尾逗号。脚本静态读取，遇到动态表达式时报告缺口。有效的 `KNOWLEDGE_SERVICE_CODE` 在输出顶层映射为 `serviceCode`。结合请求封装核对 `interfaces[].address`。组件源码路径失效时按文件名查找，`index` 入口同时匹配组件目录名。用 `--verified` 按组件 ID 补录已核实的 `source` 或 `assemblyParents`。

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

用本地 `extract_review_clues.py --prepare` 从有效的 `registrySnapshot` 生成盘点范围。小范围也可将快照传给 `knowledge_coverage_scope`。整页用 `root=page`，子树用 `root=<组件 ID>`。coveragePlan 包含页面身份、范围和原始快照；`coverageDigest` 是该计划的 SHA-256 摘要。仅兼容旧调用：未传 `registrySnapshot` 给 MCP 工具时必须显式设置 `KNOWLEDGE_PAGE_BINDINGS`。

知识读取和草稿提交依赖实现知识维护契约的服务，由 MCP 运行环境配置 `KNOWLEDGE_API_BASE`。
