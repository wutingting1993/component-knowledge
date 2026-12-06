"""Prepare and validate a page review using local files only."""
import hashlib
import json
from pathlib import Path

from coverage_check import TYPES, require, validate
from project_files import project_files, unique_file


SCRATCH_FILES = {"spec.md", "knowledge.md"}
SECTIONS = ("metrics", "interactions", "interfaces")


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def scratch_file_allowed(path):
    if ".scratch" not in path.parts:
        return True
    inside = path.parts[path.parts.index(".scratch") + 1:]
    return bool(inside) and "issues" not in inside[:-1] and path.name in SCRATCH_FILES


def document_paths(roots, topics, page, files):
    paths = {path for path in files if path.name == "GLOSSARY.md" and ".scratch" not in path.parts}
    scratch_paths = {path for path in files if ".scratch" in path.parts and path.name in SCRATCH_FILES
                     and scratch_file_allowed(path)}
    page_name = page.parent.name if page.stem == "index" else page.stem
    page_key = "".join(char for char in page_name.casefold() if char.isalnum())
    selected = {path for path in scratch_paths
                if page_key and "".join(char for char in path.parent.name.casefold() if char.isalnum()) == page_key}
    for topic in topics:
        if topic.parent == Path(".") and not topic.is_absolute():
            path = unique_file((file.parent for file in scratch_paths if file.parent.name == topic.name), ".scratch 主题")
        else:
            path = topic.resolve()
            if not topic.is_absolute() and not path.is_dir():
                path = unique_file((root / topic for root in roots if (root / topic).is_dir()), ".scratch 主题")
        require(path.is_dir() and any(path == root or root in path.parents for root in roots)
                and ".scratch" in path.parts and "issues" not in path.parts[path.parts.index(".scratch") + 1:],
                f"只允许指定项目内的相关 .scratch 目录：{topic}")
        selected.update(file for file in scratch_paths if file.parent == path)
    return sorted(paths | selected), sorted(scratch_paths - selected)


def prepare(snapshot, root, entries, discovery, documents, sources):
    components = {}
    for entry in entries:
        key = entry["componentId"]
        clues = discovery[key]
        review = {section: {} for section in SECTIONS}
        for section in SECTIONS:
            for name, source in clues[section].items():
                item = name if section == "interfaces" else {"metrics": "KNOWLEDGE", "interactions": "INTERACTION"}[section]
                record = {"item": item, "evidence": source, "gap": None,
                          "codeCheck": {"status": None, "source": source, "finding": ""}}
                if section == "interfaces":
                    fields = clues.get("interfaceFields", {}).get(name, {})
                    record["identifiedFields"] = sorted(fields)
                    record["fields"] = {field: {"codeCheck": {"status": None, "source": location, "finding": ""}}
                                        for field, location in fields.items()}
                review[section][name] = record
        components[key] = {
            "items": {item: {"status": None, "evidence": "", "changeIds": []}
                      for item in entry["requiredItems"]},
            "scan": {section: {"status": None, "evidence": ""} for section in SECTIONS},
            "review": {**review, "directions": {"inbound": "", "outbound": ""}},
            "proposedChanges": [],
        }
    return {"root": root, "registrySnapshot": snapshot, "discovery": discovery, "components": components,
            "sourceDocuments": [str(path) for path in documents], "sourceDigests": sources}


def check_sources(plan, discovery):
    recorded = plan.get("discovery")
    require(isinstance(recorded, dict), "覆盖计划缺少结构化线索 discovery")
    for component, sections in discovery.items():
        current = recorded.get(component)
        require(isinstance(current, dict), f"{component} 缺少源码线索")
        for section, clues in sections.items():
            values = current.get(section, {})
            require(isinstance(values, dict), f"{component}/{section} 线索格式无效")
            if section == "interfaceFields":
                for interface, fields in clues.items():
                    found = values.get(interface, {})
                    require(isinstance(found, dict), f"{component}/{interface} DTO 线索格式无效")
                    for key, source in fields.items():
                        require(found.get(key) == source, f"{component}/{interface} 缺少或改写了 DTO 字段线索：{key}")
            else:
                for key, source in clues.items():
                    require(values.get(key) == source, f"{component}/{section} 缺少或改写了源码线索：{key}")


def request_from_context(identity, component, changes, baseline):
    require(isinstance(baseline, dict), f"{component} 缺少服务基准")
    context = baseline.get("context")
    require(isinstance(context, dict) and "currentVersionId" in context, f"{component} 缺少成功读取的版本基准")
    version = context["currentVersionId"]
    pending_ids = context.get("pendingDraftIds")
    require(isinstance(pending_ids, list) and len(pending_ids) <= 1, f"{component} 待审草稿状态不明确")
    expected_pending = {}
    if pending_ids:
        pending = baseline.get("pending")
        require(isinstance(pending, dict) and pending.get("id") == pending_ids[0]
                and pending.get("status") == "DRAFT" and pending.get("origin") != "RESTORE"
                and type(pending.get("revision")) is int and pending["revision"] > 0,
                f"{component} 缺少可替换草稿的完整快照")
        expected_pending = {"id": pending["id"], "revision": pending["revision"]}
    request = {**identity, "componentId": component, "changes": changes, "expectedPendingDraft": expected_pending}
    if version is None:
        revision = context.get("sourceRevision")
        interfaces = baseline.get("interfaces")
        require(isinstance(revision, str) and revision.strip() and isinstance(interfaces, list) and all(
            isinstance(api, dict) and set(api) == {"method", "address"}
            and all(isinstance(value, str) and value.strip() for value in api.values()) for api in interfaces),
            f"{component} 首次基线缺少 sourceRevision 或有序接口清单")
        if any(change.get("objectType") == "COMPONENT" and change.get("objectId") == "new:component"
               for change in changes):
            require(context.get("registrationObjectId") == "new:component" and not pending_ids,
                    f"{component} 服务基准未确认可首次登记")
        request.update(sourceRevision=revision, interfaces=interfaces)
    else:
        require(isinstance(version, str) and version.strip(), f"{component} 正式版本无效")
        request["baseVersionId"] = version
    request["requestId"] = "local-review-" + digest(request)[:32]
    return request


def build_artifact(inventory, identity, documents, sources, contexts):
    require(inventory.get("sourceDigests") == sources
            and inventory.get("sourceDocuments") == [str(path) for path in documents],
            "取证来源已变化，请重新准备材料并复核受影响的条目")
    plan = {key: inventory[key] for key in ("root", "registrySnapshot", "discovery", "components")}
    coverage_digest = validate(identity, plan, offline=True)
    blocked = {}
    created_objects = {}
    for component, row in plan["components"].items():
        scans = row.get("scan")
        require(isinstance(scans, dict) and set(scans) == set(SECTIONS), f"{component} 缺少取证范围检查")
        gaps = {key: item["evidence"] for key, item in row["items"].items() if item["status"] == "blocked"}
        for change in row["proposedChanges"]:
            label = f"{component}/{change['changeId']}"
            kind, operation, object_id = (change.get(key) for key in ("objectType", "operation", "objectId"))
            require(kind in TYPES and operation in ("CREATE", "UPDATE", "LINK", "UNLINK", "UPGRADE_REFERENCE", "EXPIRE")
                    and isinstance(object_id, str) and object_id.strip(), f"{label} 缺少有效对象身份或候选操作")
            if operation == "CREATE" and kind not in ("COMPONENT", "INTERACTION", "COMPONENT_RELATION"):
                object_key = (kind, object_id)
                require(object_key not in created_objects, f"{label} 共享对象已由 {created_objects.get(object_key)} 提议创建")
                created_objects[object_key] = component
            evidence = change.get("evidence")
            require(isinstance(evidence, list) and evidence and all(
                isinstance(entry, dict) and entry.get("kind") in ("FACT", "REQUIREMENT", "INFERENCE")
                and all(isinstance(entry.get(key), str) and entry[key].strip() for key in ("source", "excerpt"))
                for entry in evidence), f"{label} 缺少有效候选证据")
            require(change.get("confirmationStatus") != "CONFIRMED" or all(
                entry["kind"] != "INFERENCE" for entry in evidence), f"{label} 推断须保留待确认状态")
        for section, check in scans.items():
            require(isinstance(check, dict) and check.get("status") in ("checked", "blocked")
                    and isinstance(check.get("evidence"), str) and check["evidence"].strip(),
                    f"{component}/{section} 缺少巡查结果或依据")
            if check["status"] == "blocked":
                item = check.get("item")
                require(isinstance(item, str) and item in gaps, f"{component}/{section} 巡查受阻须指定对应的受阻盘点项")
        if gaps:
            blocked[component] = gaps
    if contexts is not None:
        require(isinstance(contexts, dict), "服务基准必须按组件 ID 索引")
        plan["components"] = {}
        for component, row in inventory["components"].items():
            changes = row["proposedChanges"]
            request = request_from_context(identity, component, changes, contexts.get(component)) if changes else None
            plan["components"][component] = {"items": row["items"], "review": row["review"], "request": request}
        coverage_digest = validate(identity, plan)
    artifact = {"mode": "offline" if contexts is None else "submission", "coveragePlan": plan,
                "coverageDigest": coverage_digest, "sourceDigests": sources, "blocked": blocked}
    artifact["reviewDigest"] = digest(artifact)
    return artifact
