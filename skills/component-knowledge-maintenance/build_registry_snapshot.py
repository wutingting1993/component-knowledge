"""Build a page registry snapshot from frontend metadata without executing JavaScript."""
import argparse
import json
from pathlib import Path
import re
import sys

from coverage_check import require, scope
from project_files import locate_file, project_files, unique_file


ENTRY_SUFFIXES = {".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte"}
CONFIG_NAMES = {"env_control.js", "env_grey_control.js"}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"JSON 键重复：{key}")
        result[key] = value
    return result


def read_config(path, gaps):
    try:
        source = path.read_text(encoding="utf-8-sig").strip()
        assignment = re.match(r"(?:export\s+default\s+|(?:(?:export\s+)?(?:const|let|var)\s+)?"
                              r"[\w$]+(?:\.[\w$]+)*\s*=\s*)", source)
        if assignment:
            source = source[assignment.end():]
        config = json.loads(source.removesuffix(";"), object_pairs_hook=unique_object)
        require(isinstance(config, dict), "配置必须是对象")
        return config
    except (OSError, ValueError) as exc:
        gaps.append(f"{path} 无法静态读取：{exc}")
        return {}


def read_components(path, verified, gaps):
    registry = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    entries = registry.get("components") if isinstance(registry, dict) else registry
    require(isinstance(entries, (dict, list)), f"{path} 缺少组件对象或数组")
    components = {}
    rows = entries.items() if isinstance(entries, dict) else enumerate(entries)
    for key, entry in rows:
        require(isinstance(entry, dict), f"组件条目格式无效：{key}")
        meta = entry.get("meta", {})
        require(isinstance(meta, dict), f"组件 meta 格式无效：{key}")
        component_id = meta.get("id", entry.get("id", key))
        require(isinstance(component_id, str) and component_id.strip(), f"组件缺少 ID：{key}")
        require(entry.get("id", component_id) == component_id, f"组件 ID 字段冲突：{key}")
        require(not isinstance(key, str) or key == component_id, f"组件 ID 与索引不一致：{key}")
        require(component_id not in components, f"组件 ID 重复：{component_id}")
        supplemental = verified.get(component_id, {})
        require(isinstance(supplemental, dict) and supplemental.keys() <= {"source", "assemblyParents"},
                f"补录仅支持 source 和 assemblyParents：{component_id}")
        component = {
            "id": component_id,
            "name": entry.get("name") or entry.get("title") or meta.get("title"),
            "source": supplemental.get("source", entry.get("source")),
            "assemblyParents": supplemental.get("assemblyParents", entry.get("assemblyParents")),
        }
        for field in ("name", "source", "assemblyParents"):
            if not component[field]:
                gaps.append(f"{component_id} 缺少 {field}")
        if "apiDependencies" in entry:
            component["apiDependencies"] = entry["apiDependencies"]
        components[component_id] = component
    require(verified.keys() <= components.keys(), "补录包含未登记的组件 ID")
    return components


def registry_mentions_page(registry, page, root):
    try:
        components = read_components(registry, {}, [])
    except (OSError, ValueError):
        return False
    return any(isinstance(component.get("source"), str)
               and page.parent in (root / component["source"]).resolve().parents
               for component in components.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frontend_root", type=Path)
    parser.add_argument("page_name", help="页面目录名或入口文件名")
    parser.add_argument("--page-source", help="已核实的页面入口；用来消歧同名页面")
    parser.add_argument("--registry", help="已核实的注册表；用来消歧同名注册表")
    parser.add_argument("--config", help="已核实的运行配置；用来消歧同名配置")
    parser.add_argument("--system-code", help="已核实的系统编码")
    parser.add_argument("--project-code", help="已核实的项目编码")
    parser.add_argument("--verified", default="{}", help="按组件 ID 补录已核实的源码和装配关系（JSON）")
    args = parser.parse_args()
    if Path(args.page_name).name != args.page_name or args.page_name in ("", ".", ".."):
        parser.error("page_name 必须是页面目录名或文件名")
    gaps = []
    snapshot = None
    services = None
    try:
        root = args.frontend_root.resolve()
        files = list(project_files([root]))
        if args.page_source:
            page = locate_file(args.page_source, [root], files, "页面入口").resolve()
        else:
            page = unique_file((path for path in files if path.suffix in ENTRY_SUFFIXES and (
                path.name == args.page_name or path.stem == args.page_name
                or (path.parent.name == args.page_name and path.stem == "index")
            )), f"页面入口 {args.page_name}")
        require(root in page.parents, f"页面入口不在项目内：{page}")
        config = {}
        try:
            config_path = (locate_file(args.config, [root], files, "运行配置") if args.config
                           else unique_file((path for path in files if path.name in CONFIG_NAMES), "运行配置"))
            require(root in config_path.resolve().parents, f"运行配置不在项目内：{config_path}")
            config = read_config(config_path, gaps)
        except ValueError as exc:
            gaps.append(str(exc))
        services = config.get("services")
        if services is None:
            gaps.append("未提取到 services，请核对业务服务配置及请求封装")
        identity = {"systemCode": args.system_code or config.get("systemCode"),
                    "projectCode": args.project_code or config.get("projectCode"),
                    "pagePath": page.relative_to(root).as_posix()}
        verified = json.loads(args.verified, object_pairs_hook=unique_object)
        require(isinstance(verified, dict), "补录必须是按组件 ID 索引的对象")
        if args.registry:
            registry = locate_file(args.registry, [root], files, "组件注册表").resolve()
        else:
            registries = [path for path in files if path.name == "components.registry.json"]
            nearby = [path for path in registries if page.parent in path.parents]
            options = nearby or registries
            linked = ([path for path in options if registry_mentions_page(path, page, root)]
                      if len(options) > 1 and page.parent != root else [])
            registry = unique_file(linked or options, "组件注册表")
        require(root in registry.parents, f"组件注册表不在项目内：{registry}")
        components = read_components(registry, verified, gaps)
        for key, component in components.items():
            if not isinstance(component["source"], str) or not component["source"].strip():
                continue
            source = Path(component["source"])
            if not (root / source).is_file():
                matches = [file for file in files if file.name == source.name
                           and (source.stem != "index" or file.parent.name == source.parent.name)]
                source = unique_file(matches, f"{key} 组件源码 {source}")
            resolved = (root / source).resolve()
            require(root in resolved.parents, f"{key} 组件源码不在项目内：{source}")
            component["source"] = resolved.relative_to(root).as_posix()
        missing = [key for key, value in identity.items() if not isinstance(value, str) or not value.strip()]
        require(not missing, f"页面身份缺少有效字段：{', '.join(missing)}")
        candidate = {"pageIdentity": identity, "components": components}
        scope(identity, "page", candidate)
        snapshot = candidate
    except (OSError, ValueError) as exc:
        gaps.append(str(exc))

    print(json.dumps({"registrySnapshot": snapshot, "services": services, "gaps": gaps}, ensure_ascii=False))
    return 0 if snapshot is not None else 1


if __name__ == "__main__":
    sys.exit(main())
