"""Extract review clues from a component registry and explicit source files."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from coverage_check import PAGE_KEYS, require, scope, validate
from project_files import locate_file, project_files, unique_file
from review_inventory import build_artifact, check_sources, document_paths, prepare, scratch_file_allowed
from review_io import parse_json, read_json, utf8_text, write_json


SERIES = re.compile(r"const\s+\w+\s*=\s*\[((?:\s*\[[^\[\]]+\]\s*,?)+)\s*\]\s*as const", re.S)
SERIES_FIELD = re.compile(
    r"""\[\s*['"]([A-Za-z_]\w*)['"]\s*,\s*['"][^'"\n]+['"]\s*,\s*['"]#[0-9a-fA-F]{3,8}['"]\s*\]"""
)
RATE = re.compile(
    r"\.(\w+)\((?:\w+\.)?rate\("
    r"(?:\w+\.(get\w+)\(\)|(\w+)),\s*(\w+)\)\)"
)
GETTER_MAPPING = re.compile(r"\.(\w+)\(\w+\.(get\w+)\(\)\)")
ASSIGNMENT = re.compile(r"\blong\s+(\w+)\s*=\s*\w+\.(get\w+)\(\);")


def location(path, source, offset):
    return f"{path}:{source.count(chr(10), 0, offset) + 1}"


def enrich_rates(metrics, path, read):
    source = read(path)
    getters = {getter: field for field, getter in GETTER_MAPPING.findall(source)}
    variables = dict(ASSIGNMENT.findall(source))
    for match in RATE.finditer(source):
        rate, getter, numerator, denominator = match.groups()
        if rate not in metrics:
            continue
        for dependency in (getter or variables.get(numerator), variables.get(denominator)):
            if dependency in getters:
                metrics.setdefault(getters[dependency], location(path, source, match.start()))


DTO_DECLARATION = re.compile(
    r"(?m)^[ \t]*(?P<annotations>(?:@[\w.]+[^\n]*\n[ \t]*)*)"
    r"(?P<modifiers>(?:(?:private|protected|public|static|final|transient|volatile)\s+)+)"
    r"(?P<declaration>[^\n;{}]+)"
)
DTO_FIELD = re.compile(r"(?P<type>[\w.]+(?:\s*<[\w.\s,<>?\[\]]+>)?(?:\s*\[\s*\])*)\s+(?P<name>\w+)")
DTO_SEQUENCE = re.compile(r"(?:[\w.]+\.)?(?:List|Collection|Set)<([\w.]+)>")
DTO_SCALARS = set(("boolean byte short int long float double char Boolean Byte Short Integer Long Float Double Character "
                   "String BigDecimal BigInteger Date LocalDate LocalTime LocalDateTime OffsetDateTime Instant UUID").split())


def dto_fields(path, prefix, read, files, gaps, active=()):
    if path in active:
        gaps.append(f"{path} 存在循环引用：{prefix}")
        return {}
    source = read(path)
    imports = {name.rsplit(".", 1)[-1]: tuple(name.split("."))
               for name in re.findall(r"(?m)^\s*import\s+([\w.]+)\s*;", source)}
    fields = {}
    for declaration in DTO_DECLARATION.finditer(source):
        modifiers = declaration["modifiers"].split()
        if "static" in modifiers or "transient" in modifiers:
            continue
        signature = declaration["declaration"].split("=", 1)[0].strip()
        if re.match(r"(?:class|enum|interface|record|@interface)\s", signature):
            continue
        field = DTO_FIELD.fullmatch(signature)
        where = location(path, source, declaration.start("declaration"))
        if field is None:
            if "(" not in signature:
                gaps.append(f"{where} 未识别字段声明：{signature}")
            continue
        field_type = re.sub(r"\s+", "", field["type"])
        key = f"{prefix}.{field['name']}"
        annotations = declaration["annotations"]
        if "@JsonIgnore" in annotations and re.search(r"@JsonIgnore\s*(?:\(\s*true\s*\))?\s*$", annotations):
            continue
        alias = re.search(r'@JsonProperty\(\s*(?:value\s*=\s*)?"([^"]+)"', annotations)
        if alias:
            key = f"{prefix}.{alias[1]}"
        sequence = DTO_SEQUENCE.fullmatch(field_type)
        nested_type = (sequence[1] if sequence else (field_type[:-2] if field_type.endswith("[]") else field_type)).rsplit(".", 1)[-1]
        unwrapped = "@JsonUnwrapped" in annotations
        if not unwrapped:
            fields[key] = where
        if nested_type in DTO_SCALARS and not unwrapped:
            continue
        nested_path = path.with_name(nested_type + ".java")
        if not nested_path.is_file() and nested_type in imports:
            package = imports[nested_type][:-1]
            matches = [file for file in files if file.name == nested_path.name
                       and file.parent.parts[-len(package):] == package]
            if len(matches) == 1:
                nested_path = matches[0]
        if nested_path.is_file():
            if re.search(r"\benum\s+" + re.escape(nested_type) + r"\b", read(nested_path)) and not unwrapped:
                continue
            child_prefix = prefix if unwrapped else key + ("[]" if sequence or field_type.endswith("[]") else "")
            fields.update(dto_fields(nested_path, child_prefix, read, files, gaps, (*active, path)))
        else:
            gaps.append(f"{where} 未能静态展开 {key} 的类型 {field_type}")
    if not fields:
        gaps.append(f"{path} 未提取到 {prefix} 字段")
    return fields


def component_tags(source):
    return re.finditer(r"<([A-Z]\w*)\b([^<]*?)\s*/>", source, re.S)


def state_links(snapshot, project_root, page_path, target, read, callbacks):
    page = read(page_path)
    tracks = {}
    for control in component_tags(page):
        control_id, props = control.groups()
        if control_id not in snapshot["components"]:
            continue
        for callback in re.finditer(r"\b(on[A-Z]\w*)\s*=\s*\{\s*(\w+(?:\.\w+)*)\s*\}", props):
            if control_id == target:
                where = location(page_path, page, control.start(2) + callback.start())
                callbacks[f"{callback[1]}={callback[2]}@{where}"] = where
            if "." not in callback[2]:
                trace_state_links(snapshot, project_root, page_path, page, control, callback[2], target, tracks, read)
    return tracks


def trace_state_links(snapshot, project_root, page_path, page, control, setter, target, tracks, read):
    control_id = control[1]
    state = re.search(r"\[\s*(\w+)\s*,\s*" + re.escape(setter) + r"\s*\]\s*=\s*useState", page)
    if not state:
        return
    # Follow named request results written into a state setter and handed to a child.
    for request in re.finditer(r"\b(?:\w+\.)*\w+\(" + re.escape(state[1]) + r"\)\.then\(\s*\((\w+)\)", page):
        effect_end = page.find("}, [", request.end())
        if effect_end < 0 or not re.search(r"\b" + re.escape(state[1]) + r"\b", page[effect_end:page.find("]", effect_end)]):
            continue
        for store in re.finditer(r"\b(\w+)\(" + re.escape(request[1]) + r"\)", page[request.end():effect_end]):
            result = re.search(r"\[\s*(\w+)\s*,\s*" + re.escape(store[1]) + r"\s*\]\s*=\s*useState", page)
            if not result:
                continue
            for parent in component_tags(page):
                parent_id, parent_props = parent.groups()
                prop = re.search(r"\b(\w+)=\{" + re.escape(result[1]) + r"\}", parent_props)
                if not prop or parent_id not in snapshot["components"]:
                    continue
                target_matches = parent_id == target
                if not target_matches and parent_id in snapshot["components"][target]["assemblyParents"]:
                    parent_path = project_root / snapshot["components"][parent_id]["source"]
                    target_matches = any(
                        child[1] == target and re.search(r"=\{" + re.escape(prop[1]) + r"\}", child[2])
                        for child in component_tags(read(parent_path))
                    )
                if target_matches and control_id != target:
                    tracks[f"{control_id}:{state[1]}:{target}"] = (
                        f"{location(page_path, page, control.start())}; "
                        f"{location(page_path, page, request.start())}; "
                        f"{location(page_path, page, parent.start())}"
                    )


def write_output(path, result):
    path = path.absolute()
    write_json(path, result)
    keys = ("mode", "reviewDigest", "coverageDigest", "submissionReady", "submissionBlocked", "sourceDocuments")
    return {"output": str(path), **{key: result[key] for key in keys if key in result}}


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="strict", newline="\n")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace", newline="\n")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--frontend-root", "--project-root", dest="project_root", metavar="FRONTEND_ROOT",
                        type=Path, required=True,
                        help="Frontend root used to resolve page and component paths from the registry snapshot")
    parser.add_argument("--root", required=True)
    parser.add_argument("--rate-source", type=Path, help="Java source containing a rate calculation and metric accessors")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare", action="store_true", help="Generate a page review inventory")
    mode.add_argument("--check-plan", type=Path, help="Validate the local review and emit checked candidates")
    parser.add_argument("--evidence-root", type=Path, action="append", default=[],
                        help="Additional project root containing relevant GLOSSARY.md or .scratch")
    parser.add_argument("--scratch-topic", type=Path, action="append", default=[], help="Relevant .scratch directory")
    parser.add_argument("--source", type=Path, action="append", default=[], help="Additional verified evidence file")
    parser.add_argument("--contexts", type=Path, help="Saved service baselines to generate submission requests")
    parser.add_argument("--approved-digest", help="Recheck the exact locally approved artifact")
    parser.add_argument("--page-source", type=Path, help="React source with local state and component assembly")
    parser.add_argument("--observations", type=Path,
                        help="JSON array of observed component interactions from a project runtime probe")
    parser.add_argument("--dto", nargs=3, action="append", default=[],
                        metavar=("INTERFACE_KEY", "REQUEST_DTO", "RESPONSE_DTO"))
    parser.add_argument("--response-dto", nargs=2, action="append", default=[],
                        metavar=("INTERFACE_KEY", "RESPONSE_DTO"),
                        help="Discover response fields for a verified interface without a request DTO")
    parser.add_argument("--output", type=Path, help="Write the validated JSON file and print a short summary")
    args = parser.parse_args()
    try:
        result = run(args)
        if args.output is not None:
            blocked = result.get("submissionBlocked")
            if blocked:
                if result["mode"] == "offline":
                    ready = any("validationError" not in row for row in result["coveragePlan"]["components"].values())
                else:
                    ready = bool(result["submissionReady"])
                require(ready, "\n".join(blocked.values()))
            result = write_output(args.output, result)
            if args.prepare:
                result["evidenceRoots"] = sorted({str(path.resolve())
                                                  for path in (args.project_root, *args.evidence_root)})
    except (OSError, ValueError) as exc:
        prefix = "本轮未生成产物：\n" if args.output is not None else ""
        parser.error(prefix + str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


def read_pending_snapshot(path, context, expected):
    pending = read_json(path)
    require(isinstance(pending, dict) and pending.get("tool") == "read_knowledge_draft"
            and pending.get("reviewRunId") == context.get("reviewRunId")
            and isinstance(pending.get("arguments"), dict) and isinstance(pending.get("data"), dict)
            and isinstance(pending["data"].get("id"), str)
            and pending["arguments"].get("draftId") == pending["data"]["id"]
            and all(pending["arguments"].get(key) == expected[key] for key in ("systemCode", "projectCode"))
            and context["data"].get("pendingDraftIds") == [pending["data"]["id"]],
            f"{expected['componentId']} 的待审草稿快照与 MCP 基准不匹配")
    return pending["data"]


def read_context_files(path, identity, component, row):
    require("contextSnapshot" in row and row.keys() <= {"contextSnapshot", "pendingSnapshot"},
            "必须提供组件基准快照，且不能混用 MCP 快照和内联基准")
    require(all(isinstance(value, str) and value for value in row.values()), "MCP 快照路径必须为非空字符串")
    context = read_json(path.parent / row["contextSnapshot"])
    expected = {key: identity[key] for key in PAGE_KEYS}
    expected["componentId"] = component
    require(isinstance(context, dict) and context.get("tool") == "read_component_knowledge"
            and isinstance(context.get("arguments"), dict) and isinstance(context.get("reviewRunId"), str)
            and bool(context["reviewRunId"].strip())
            and all(context["arguments"].get(key) == value for key, value in expected.items())
            and isinstance(context.get("data"), dict), f"{component} 的 MCP 基准类型或身份不匹配")
    baseline = {"context": context["data"]}
    if "interfaces" in context["arguments"]:
        baseline["interfaces"] = context["arguments"]["interfaces"]
    if "pendingSnapshot" in row:
        baseline["pending"] = read_pending_snapshot(path.parent / row["pendingSnapshot"], context, expected)
    return baseline, context["reviewRunId"]


def load_contexts(path, identity):
    contexts = read_json(path)
    require(isinstance(contexts, dict), "服务基准必须按组件 ID 索引")
    review_run_id = None
    for component, row in contexts.items():
        if not isinstance(row, dict) or not {"contextSnapshot", "pendingSnapshot"} & row.keys():
            continue
        try:
            baseline, run_id = read_context_files(path, identity, component, row)
        except (OSError, ValueError) as exc:
            contexts[component] = {"snapshotError": str(exc)}
            continue
        if review_run_id is None:
            review_run_id = run_id
        require(run_id == review_run_id, f"{component} 的基准快照来自不同整理任务")
        contexts[component] = baseline
    return contexts


def evidence_files(args, roots, local_inventory):
    if not any((local_inventory, args.dto, args.response_dto, args.rate_source, args.page_source, args.observations)):
        return [], []
    files = list(project_files(roots, scratch=local_inventory))
    ordinary = [path for path in files if ".scratch" not in path.parts]
    return files, ordinary


def locate_dto_inputs(dto_args, response_args, roots, ordinary):
    dto_inputs = {key: (locate_file(request, roots, ordinary, f"{key} 请求 DTO"),
                        locate_file(response, roots, ordinary, f"{key} 响应 DTO"))
                  for key, request, response in dto_args}
    dto_inputs.update({key: (None, locate_file(response, roots, ordinary, "响应 DTO"))
                       for key, response in response_args})
    require(len(dto_inputs) == len(dto_args) + len(response_args), "接口 DTO 参数重复")
    return dto_inputs


def collect_discovery(args, snapshot, entries, roots, ordinary, dto_inputs, local_inventory, read):
    discovery = {}
    used_dtos = set()
    page_source = args.project_root / snapshot["pageIdentity"]["pagePath"] if local_inventory else None
    if args.page_source:
        page_source = locate_file(args.page_source, roots, ordinary, "页面入口")
    if page_source is not None:
        require(page_source.is_file(), f"在 --frontend-root {args.project_root.resolve()} 下找不到页面入口 {page_source}；请传构建快照时使用的前端根目录")
    rate_source = locate_file(args.rate_source, roots, ordinary, "指标计算源码") if args.rate_source else None
    for entry in entries:
        path = args.project_root / entry["source"]
        require(path.is_file(), f"在 --frontend-root {args.project_root.resolve()} 下找不到组件源码 {path}；请核对前端根目录和快照路径")
        source = read(path)
        metrics = {}
        for series in SERIES.finditer(source):
            for field in SERIES_FIELD.finditer(series[1]):
                metrics[field[1]] = location(path, source, series.start(1) + field.start())
        if rate_source:
            enrich_rates(metrics, rate_source, read)
        callbacks = {}
        interactions = state_links(snapshot, args.project_root, page_source, entry["componentId"], read, callbacks) if page_source else {}
        discovery[entry["componentId"]] = {
            "metrics": metrics,
            "interactions": interactions,
            "interfaces": {
                item: str(args.snapshot) for item in entry["requiredItems"]
                if item.startswith(("direct:", "upstream:"))
            },
        }
        row = discovery[entry["componentId"]]
        if callbacks:
            row["callbackCandidates"] = callbacks
        for key in row["interfaces"].keys() & dto_inputs.keys():
            request, response = dto_inputs[key]
            fields = {}
            dto_sources = {}
            for direction, prefix, path in (("request", "request", request), ("response", "response.data", response)):
                if path is None:
                    continue
                gaps = []
                fields.update(dto_fields(path, prefix, read, ordinary, gaps))
                dto_sources[direction] = {"source": str(path), "gaps": gaps}
            row.setdefault("interfaceFields", {})[key] = fields
            row.setdefault("dtoSources", {})[key] = dto_sources
            used_dtos.add(key)
    if args.observations:
        path = locate_file(args.observations, roots, ordinary, "运行证据")
        add_observations(parse_json(path, read(path)), snapshot["components"], discovery)
    require(not dto_inputs.keys() - used_dtos,
            "DTO 对应接口不在提取范围：" + ", ".join(sorted(dto_inputs.keys() - used_dtos)))
    return discovery


def add_observations(observations, components, discovery):
    require(isinstance(observations, list), "运行证据须为数组")
    names = ("key", "sourceComponent", "targetComponent", "triggerEvidence", "effectEvidence")
    for observation in observations:
        if not isinstance(observation, dict) or any(
            not isinstance(observation.get(name), str) or not observation[name].strip() for name in names
        ):
            raise ValueError("运行证据缺少稳定键、组件身份或触发与响应证据")
        source_id, target_id = observation["sourceComponent"], observation["targetComponent"]
        if source_id == target_id or not {source_id, target_id} <= components.keys():
            raise ValueError("运行证据的组件身份与快照不一致")
        for component in (source_id, target_id):
            if component in discovery:
                key = f"runtime:{observation['key']}"
                interactions = discovery[component]["interactions"]
                require(key not in interactions, f"运行证据键重复：{key}")
                interactions[key] = f"{observation['triggerEvidence']}; {observation['effectEvidence']}"


def read_plan(args, snapshot):
    if not args.check_plan:
        return None
    plan = read_json(args.check_plan)
    require(isinstance(plan, dict) and plan.get("root") == args.root and plan.get("registrySnapshot") == snapshot,
            "计划与提取输入的范围或快照不一致")
    return plan


def finish_review(args, identity, plan, discovery, documents, sources, local_inventory):
    if plan is None:
        return discovery
    check_sources(plan, discovery)
    if not local_inventory:
        validate(identity, plan)
        return discovery
    contexts = load_contexts(args.contexts, identity) if args.contexts else None
    artifact = build_artifact(plan, identity, documents, sources, contexts)
    require(args.approved_digest is None or args.approved_digest == artifact["reviewDigest"],
            "候选与获批摘要不一致，请重新核对审批")
    return artifact


def run(args):
    require(args.check_plan or args.contexts is None and args.approved_digest is None,
            "服务基准和获批摘要只能用于 --check-plan")
    sources = {}
    source_texts = {}

    def read(path):
        resolved = path.resolve()
        require(scratch_file_allowed(path.absolute()) and scratch_file_allowed(resolved),
                f"取证文件超出 .scratch 读取范围：{path}")
        if resolved not in source_texts:
            data = resolved.read_bytes()
            sources[str(resolved)] = hashlib.sha256(data).hexdigest()
            source_texts[resolved] = utf8_text(resolved, data).replace("\r\n", "\n").replace("\r", "\n")
        return source_texts[resolved]

    snapshot = parse_json(args.snapshot, read(args.snapshot))
    if isinstance(snapshot, dict) and "registrySnapshot" in snapshot:
        require(isinstance(snapshot["registrySnapshot"], dict),
                f"{args.snapshot} 未成功定位页面：{snapshot.get('gaps', [])}")
        snapshot = snapshot["registrySnapshot"]
    require(isinstance(snapshot, dict) and isinstance(snapshot.get("pageIdentity"), dict),
            f"{args.snapshot} 缺少有效的 pageIdentity")
    identity = snapshot["pageIdentity"]
    entries = scope(identity, args.root, snapshot)
    plan = read_plan(args, snapshot)
    local_inventory = args.prepare or (plan is not None and "sourceDigests" in plan)
    roots = {path.resolve() for path in (args.project_root, *args.evidence_root)}
    files, ordinary = evidence_files(args, roots, local_inventory)
    dto_inputs = locate_dto_inputs(args.dto, args.response_dto, roots, ordinary)
    documents = []
    document_candidates = []
    if local_inventory:
        documents, document_candidates = document_paths(
            roots, args.scratch_topic, Path(identity["pagePath"]), files, [entry["componentId"] for entry in entries])
        sources_found = [locate_file(value, roots, ordinary, "附加证据") for value in args.source]
        for path in (*documents, *sources_found):
            read(path)
    require(local_inventory or args.contexts is None and args.approved_digest is None,
            "生成或复核候选需要先用 --prepare 生成盘点记录")
    discovery = collect_discovery(args, snapshot, entries, roots, ordinary, dto_inputs, local_inventory, read)
    if args.prepare:
        inventory = prepare(snapshot, args.root, entries, discovery, documents, sources)
        inventory["sourceDocumentCandidates"] = [str(path) for path in document_candidates]
        return inventory
    return finish_review(args, identity, plan, discovery, documents, sources, local_inventory)


if __name__ == "__main__":
    main()
