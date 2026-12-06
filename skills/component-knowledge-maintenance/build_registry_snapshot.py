"""Build a page registry snapshot from frontend metadata without executing JavaScript."""
import argparse
import json
from pathlib import Path
import re
import sys

from coverage_check import require, scope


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frontend_root", type=Path)
    parser.add_argument("page_name", help="src/pages 下的目录名")
    parser.add_argument("--system-code", help="已核实的系统编码")
    parser.add_argument("--project-code", help="已核实的项目编码")
    parser.add_argument("--verified", default="{}", help="按组件 ID 补录已核实的源码和装配关系（JSON）")
    args = parser.parse_args()
    if Path(args.page_name).name != args.page_name or args.page_name in ("", ".", ".."):
        parser.error("page_name 必须是单个页面目录名")

    page_dir = Path("src/pages") / args.page_name
    page_entry = page_dir / "index.tsx"
    gaps = []
    config_path = args.frontend_root / "public/env_control.js"
    if not config_path.is_file():
        config_path = args.frontend_root / "public/env_grey_control.js"
    config = read_config(config_path, gaps)
    services = config.get("services")
    if services is None:
        gaps.append("未提取到 services，请核对业务服务配置及请求封装")
    identity = {
        "systemCode": args.system_code or config.get("systemCode"),
        "projectCode": args.project_code or config.get("projectCode"),
        "pagePath": page_entry.as_posix(),
    }
    snapshot = None
    try:
        require((args.frontend_root / page_entry).is_file(), f"找不到页面入口文件：{page_entry}")
        verified = json.loads(args.verified, object_pairs_hook=unique_object)
        require(isinstance(verified, dict), "补录必须是按组件 ID 索引的对象")
        registries = [args.frontend_root / page_dir / name for name in (
            "other/metadata/components.registry.json", "other/dev/components.registry.json", "components.registry.json",
        )]
        registry = next((path for path in registries if path.is_file()), registries[0])
        components = read_components(registry, verified, gaps)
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
