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
JS_COMMENT = r"//[^\r\n]*|/\*[\s\S]*?\*/"
RUNTIME_TOKEN = re.compile(
    rf"""(?P<comment>{JS_COMMENT})|(?P<single>'(?:[^'\\\r\n]|\\[^\r\n])*')"""
    r"""|"(?:[^"\\\r\n]|\\[^\r\n])*"|[{}\[\]:,;]|[^\s{}\[\]:,;/'"]+|(?P<invalid>[^\s])"""
)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"JSON 键重复：{key}")
        result[key] = value
    return result


def runtime_object_json(source):
    tokens = []
    for match in RUNTIME_TOKEN.finditer(source):
        require(match.lastgroup != "invalid", "运行配置含无效字符或未闭合的字符串或注释")
        if match.lastgroup == "comment":
            continue
        token = match[0]
        if match.lastgroup == "single":
            content = re.sub(r"""\\.|["]""", lambda item: {
                r"\'": "'", '"': r'\"',
            }.get(item[0], item[0]), token[1:-1])
            token = '"' + content + '"'
        tokens.append(token)
    if tokens and tokens[-1] == ";":
        tokens.pop()
    normalized = []
    for index, token in enumerate(tokens):
        following = tokens[index + 1] if index + 1 < len(tokens) else None
        if token == "," and following in ("}", "]") and index > 0 and tokens[index - 1] not in ("{", "["):
            continue
        if following == ":" and re.fullmatch(r"[A-Za-z_$][\w$]*", token):
            token = json.dumps(token)
        normalized.append(token)
    return " ".join(normalized)


def read_config(path):
    try:
        source = path.read_text(encoding="utf-8-sig").strip()
        source = re.sub(rf"\A(?:\s|{JS_COMMENT})*", "", source)
        runtime = re.match(r"window\s*\.\s*__env__\s*=", source)
        require(runtime is not None, "运行配置必须使用 window.__env__ = { ... }")
        config = json.loads(runtime_object_json(source[runtime.end():]), object_pairs_hook=unique_object)
        require(isinstance(config, dict), "配置必须是对象")
        return config
    except (OSError, ValueError) as exc:
        raise ValueError(f"{path} 无法静态读取：{exc}") from exc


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
    parser.add_argument("--verified", default="{}", help="按组件 ID 补录已核实的源码和装配关系（JSON）")
    args = parser.parse_args()
    if Path(args.page_name).name != args.page_name or args.page_name in ("", ".", ".."):
        parser.error("page_name 必须是页面目录名或文件名")
    gaps = []
    snapshot = None
    service_code = None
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
        config_path = (locate_file(args.config, [root], files, "运行配置") if args.config
                       else unique_file((path for path in files if path.name in CONFIG_NAMES), "运行配置"))
        require(root in config_path.resolve().parents, f"运行配置不在项目内：{config_path}")
        config = read_config(config_path)
        identity = {"systemCode": config.get("KNOWLEDGE_SYSTEM_CODE"),
                    "projectCode": config.get("KNOWLEDGE_PROJECT_CODE"),
                    "pagePath": page.relative_to(root).as_posix()}
        missing = [key for key, value in identity.items() if not isinstance(value, str) or not value.strip()]
        require(not missing, f"{config_path} 缺少有效页面身份字段：{', '.join(missing)}")
        service_code = config.get("KNOWLEDGE_SERVICE_CODE")
        if not isinstance(service_code, str) or not service_code.strip():
            gaps.append("缺少有效的 KNOWLEDGE_SERVICE_CODE，请核对运行配置及请求封装")
            service_code = None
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
        candidate = {"pageIdentity": identity, "components": components}
        scope(identity, "page", candidate)
        snapshot = candidate
    except (OSError, ValueError) as exc:
        gaps.append(str(exc))

    result = {"registrySnapshot": snapshot, "gaps": gaps}
    if service_code is not None:
        result["serviceCode"] = service_code
    print(json.dumps(result, ensure_ascii=False))
    return 0 if snapshot is not None else 1


if __name__ == "__main__":
    sys.exit(main())
