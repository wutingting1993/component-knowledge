#!/usr/bin/env python3
"""Cross-check MCP tool declarations against the contract doc and backend DTOs/routes."""
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "component-knowledge-maintenance"
DOC = SKILL / "references" / "contracts" / "knowledge-ingestion.md"
CONTROLLERS = ROOT / "src" / "main" / "java" / "com" / "cmbchina" / "adapter" / "knowledge" / "web"
DTO_DIR = ROOT / "src" / "main" / "java" / "com" / "cmbchina" / "application" / "knowledge" / "api" / "dto" / "maintenance"
LOCAL_FIELDS = {"coveragePlan", "coverageDigest", "approvalToken", "confirmWrite", "confirmPublish",
                "confirmDiscard", "frontendRoot", "registryPath", "reviewRunId"}
EXPECTED_TOOL_COUNT = 24


def load_server():
    spec = importlib.util.spec_from_file_location("knowledge_server_contract", SKILL / "server.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(SKILL))
    spec.loader.exec_module(module)
    return module


def document_rows():
    text = DOC.read_text(encoding="utf-8")
    section = text.split("## 工具清单", 1)[1].split("## ", 1)[0]
    rows = {}
    for line in section.splitlines():
        match = re.match(r"\|\s*`([a-z_]+)`\s*\|", line)
        if match:
            rows[match.group(1)] = [part.strip() for part in line.split("|")]
    return rows


def contract_section(link):
    match = re.fullmatch(r"\[[^\]]+\]\(([^)#]+)(?:#([^)]*))?\)", link)
    if match is None:
        raise ValueError("契约列必须是 Markdown 文档链接")
    filename, anchor = match.groups()
    source = (DOC.parent / filename).read_text(encoding="utf-8")
    if anchor is None:
        return source
    heading = re.search(rf"^(#+)[ \t]+`?{re.escape(anchor)}`?[ \t]*$", source, re.MULTILINE)
    if heading is None:
        raise ValueError(f"契约章节不存在：{filename}#{anchor}")
    body = source[heading.end():]
    following = re.search(rf"^#{{1,{len(heading[1])}}}\s+", body, re.MULTILINE)
    return body[:following.start()] if following else body


def request_fields(section):
    rows = re.search(
        r"^\|\s*字段\s*\|[^\n]*\|\s*必填\s*\|[^\n]*\n"
        r"\|[^\n]*\n((?:\|[^\n]*\n)+)",
        section, re.MULTILINE,
    )
    if rows is None:
        raise ValueError("缺少逐字段请求表")
    required, optional = set(), set()
    for row in rows[1].splitlines():
        cells = [cell.strip() for cell in row.split("|")]
        name = re.fullmatch(r"`([A-Za-z_][A-Za-z0-9_]*)`", cells[1])
        if name is None or cells[3] not in ("是", "否"):
            raise ValueError(f"请求字段须一行一项并标明必填：{row}")
        if name[1] in required or name[1] in optional:
            raise ValueError(f"请求字段重复：{name[1]}")
        (required if cells[3] == "是" else optional).add(name[1])
    return required, optional


def verify_examples(section, tool, required, optional):
    for raw in re.findall(r"^\s*```json\s*\n(.*?)^\s*```\s*$", section, re.MULTILINE | re.DOTALL):
        example = json.loads(raw)
        if not isinstance(example, dict):
            continue
        if example.get("method") == "tools/call":
            example = example.get("params")
            if not isinstance(example, dict):
                raise ValueError("MCP 调用示例缺少 params 对象")
        elif "arguments" not in example:
            continue
        if example.get("name") != tool:
            raise ValueError("MCP 调用示例的工具名与契约不一致")
        arguments = example.get("arguments")
        if not isinstance(arguments, dict) or not set(required) <= arguments.keys() <= set((*required, *optional)):
            raise ValueError("MCP 调用示例的 arguments 与工具字段声明不一致")


def java_routes():
    routes = set()
    for source in CONTROLLERS.glob("*.java"):
        text = source.read_text(encoding="utf-8")
        base_match = re.search(r'@RequestMapping\("([^"]+)"\)', text)
        base = base_match.group(1) if base_match else ""
        for post in re.findall(r'@PostMapping\("([^"]+)"\)', text):
            routes.add((base + post).replace("//", "/"))
    return routes


def dto_fields(name):
    text = (DTO_DIR / name).read_text(encoding="utf-8")
    return set(re.findall(r"private\s+[\w<>,.@\s]+\s+(\w+)\s*;", text))


def verify():
    server = load_server()
    rows = document_rows()
    routes = java_routes()
    maintenance_fields = dto_fields("MaintenanceRequest.java")
    legacy_fields = dto_fields("LegacyCrudRequest.java")
    registration_fields = {
        "register_page": dto_fields("PageRegistrationRequest.java"),
        "register_page_components": dto_fields("ComponentRegistrationRequest.java"),
    }
    errors = []
    if len(server.TOOLS) != EXPECTED_TOOL_COUNT:
        errors.append(f"工具数应为 {EXPECTED_TOOL_COUNT}，实际 {len(server.TOOLS)}")
    if len(rows) != len(server.TOOLS):
        errors.append(f"文档工具行数 {len(rows)} 与实际工具数 {len(server.TOOLS)} 不一致")
    for name, (path, required, optional, _) in server.TOOLS.items():
        cells = rows.get(name)
        if cells is None:
            errors.append(f"文档缺少工具行：{name}")
            continue
        if len(cells) != 5:
            errors.append(f"{name} 工具索引列数不正确")
            continue
        try:
            section = contract_section(cells[3])
            doc_required, doc_optional = request_fields(section)
            if (doc_required, doc_optional) != (set(required), set(optional)):
                raise ValueError("文档必填或可选字段与工具声明不一致")
            verify_examples(section, name, required, optional)
        except (OSError, ValueError) as error:
            errors.append(f"{name}：{error}")
        if path:
            expected_route = "/api/v1/knowledge/maintenance/" + path
            if expected_route not in routes:
                errors.append(f"{name} 后端缺少路由：{expected_route}")
            fields = legacy_fields if path.startswith("legacy/") else registration_fields.get(name, maintenance_fields)
            forwarded = (set(required) | set(optional)) - LOCAL_FIELDS
            if name == "register_page_components":
                forwarded.add("components")
            for field in sorted(forwarded - fields):
                errors.append(f"{name} 参数 {field} 不在后端 DTO 中")
            if cells[2] != f"`/{path}`":
                errors.append(f"{name} 文档后端端点与声明不一致：{path}")
        elif cells[2] != "本地":
            errors.append(f"{name} 文档应标为本地工具")
    for name in rows:
        if name not in server.TOOLS:
            errors.append(f"文档列出未知工具：{name}")
    if "interfaces" not in server.TOOLS["submit_initial_knowledge_draft"][1]:
        errors.append("首次基线工具缺少 interfaces 必填声明")
    return errors


def main():
    errors = verify()
    if errors:
        print("MCP 契约检查失败：")
        for error in errors:
            print("- " + error)
        return 1
    print("MCP 契约检查通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
