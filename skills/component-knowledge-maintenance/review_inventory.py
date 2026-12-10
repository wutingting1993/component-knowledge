"""Prepare and validate a page review using local files only."""
import hashlib
import json
from pathlib import Path

from check_submission_baseline import draft_snapshot
from coverage_check import PAGE_KEYS, TYPES, formal_id, require, scope, validate, validate_component
from project_files import project_files, unique_file
from review_findings import expand_findings, resolve_component_change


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


def scratch_topic_path(topic, roots, scratch_paths):
    if topic.parent == Path(".") and not topic.is_absolute():
        return unique_file((file.parent for file in scratch_paths if file.parent.name == topic.name), ".scratch 主题")
    path = topic.resolve()
    if not topic.is_absolute() and not path.is_dir():
        return unique_file((root / topic for root in roots if (root / topic).is_dir()), ".scratch 主题")
    return path


def in_scratch_root(path, roots):
    return (path.is_dir() and any(path == root or root in path.parents for root in roots)
            and ".scratch" in path.parts and "issues" not in path.parts[path.parts.index(".scratch") + 1:])


def topic_key(name):
    return "".join(char for char in name.casefold() if char.isalnum())


def document_paths(roots, topics, page, files, components=()):
    paths = {path for path in files if path.name == "GLOSSARY.md" and ".scratch" not in path.parts}
    scratch_paths = {path for path in files if ".scratch" in path.parts and scratch_file_allowed(path)}
    page_name = page.parent.name if page.stem == "index" else page.stem
    page_key = topic_key(page_name)
    selected = {path for path in scratch_paths if page_key and topic_key(path.parent.name) == page_key}
    for topic in topics:
        searched = "、".join(str(root) for root in sorted(roots))
        try:
            path = scratch_topic_path(topic, roots, scratch_paths)
        except ValueError as exc:
            raise ValueError(f".scratch 主题 {topic} 无法在这些项目根定位：{searched}。主题位于其他仓库时，请用 --evidence-root 指定其项目根。{exc}") from exc
        matches = {file for file in scratch_paths if file.parent == path}
        require(any(path == root or root in path.parents for root in roots),
                f".scratch 主题 {path} 不在搜索范围；请用 --evidence-root 指定包含它的项目根。已搜索：{searched}")
        require(in_scratch_root(path, roots) and matches,
                f".scratch 主题 {path} 缺少可用的 spec.md / knowledge.md，或位于已排除的 issues 目录")
        selected.update(matches)
    candidates = {path.parent for path in scratch_paths - selected}
    keys = {topic_key(name) for name in (page_name, *components)} - {""}
    return sorted(paths | selected), sorted(candidates, key=lambda path: (
        not any(key in topic_key(path.name) for key in keys), str(path)))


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
                    if name in clues.get("dtoSources", {}):
                        record["dtoReview"] = {direction: {"status": None, "evidence": ""}
                                               for direction in clues["dtoSources"][name]}
                review[section][name] = record
        if clues.get("callbackCandidates"):
            review["callbackReview"] = {name: {"status": None, "evidence": ""} for name in clues["callbackCandidates"]}
        components[key] = {
            "findings": {},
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


def expected_pending_draft(component, baseline, pending_ids):
    require(isinstance(pending_ids, list) and len(pending_ids) <= 1, f"{component} 待审草稿状态不明确")
    if not pending_ids:
        return {}
    pending = baseline.get("pending")
    require(isinstance(pending, dict) and pending.get("id") == pending_ids[0]
            and pending.get("status") == "DRAFT" and pending.get("origin") in ("SESSION", "MANUAL", "MIGRATION")
            and type(pending.get("revision")) is int and pending["revision"] > 0,
            f"{component} 缺少可替换草稿的完整快照")
    return {"id": pending["id"], "revision": pending["revision"]}


def initial_baseline(component, context, interfaces):
    revision = context.get("sourceRevision")
    require(isinstance(revision, str) and revision.strip() and isinstance(interfaces, list) and all(
        isinstance(api, dict) and set(api) == {"method", "address"}
        and all(isinstance(value, str) and value.strip() for value in api.values()) for api in interfaces),
        f"{component} 首次基线缺少 sourceRevision 或有序接口清单")
    return {"sourceRevision": revision, "interfaces": interfaces}


def has_component_registration(changes):
    return any(change.get("objectType") == "COMPONENT" and change.get("objectId") == "new:component"
               for change in changes)


def request_from_context(identity, component, changes, baseline):
    require(isinstance(baseline, dict), f"{component} 缺少服务基准")
    context = baseline.get("context")
    require(isinstance(context, dict) and "currentVersionId" in context, f"{component} 缺少成功读取的版本基准")
    version = context["currentVersionId"]
    pending_ids = context.get("pendingDraftIds")
    expected_pending = expected_pending_draft(component, baseline, pending_ids)
    request = {**identity, "componentId": component, "changes": changes, "expectedPendingDraft": expected_pending}
    if version is None:
        request.update(initial_baseline(component, context, baseline.get("interfaces")))
        if has_component_registration(changes):
            require(context.get("registrationObjectId") == "new:component" and not pending_ids,
                    f"{component} 服务基准未确认可首次登记")
    else:
        require(isinstance(version, str) and version.strip(), f"{component} 正式版本无效")
        require(not has_component_registration(changes), f"{component} 已有正式版本，组件变更须引用已登记对象")
        request["baseVersionId"] = version
    request["requestId"] = "local-review-" + digest(request)[:32]
    return request


def preserve_pending_changes(request, items, baseline):
    if not request["expectedPendingDraft"]:
        return items, None
    pending = baseline["pending"]
    identity = pending.get("identity")
    require(isinstance(identity, dict) and all(identity.get(key) == request[key]
            for key in ("systemCode", "projectCode", "pagePath", "componentId")), "待审草稿与本组件身份不匹配")
    require("baseVersionId" in pending and pending["baseVersionId"] == request.get("baseVersionId"),
            "待审草稿基准已变化，须先核对人工修订")
    previous = pending.get("changes")
    require(isinstance(previous, list) and previous and pending.get("issues") == [], "缺少可替换草稿的完整快照")
    by_object = {}
    for old in previous:
        require(isinstance(old, dict) and all(isinstance(old.get(key), str) and old[key].strip()
                for key in ("objectType", "objectId", "changeId")), "已有候选缺少对象身份或 changeId")
        key = (old["objectType"], old["objectId"])
        require(key not in by_object, f"既有对象有多笔变更，须人工核对：{old['changeId']}")
        by_object[key] = old
    additions = []
    aliases = {}
    for change in request["changes"]:
        old = by_object.get((change["objectType"], change["objectId"]))
        if old is None:
            additions.append(change)
            continue
        different = sorted(key for key in (old.keys() | change.keys()) - {"changeId", "evidence"}
                           if old.get(key) != change.get(key))
        require(not different, f"待审候选 {old['changeId']} 与本次 {change['changeId']} 冲突：{'、'.join(different)}")
        aliases[change["changeId"]] = old["changeId"]
    changes = [*previous, *additions]
    require(len({change["changeId"] for change in changes}) == len(changes), "既有候选与本次候选的 changeId 冲突")
    groups = {change["atomicGroupId"] for change in previous if isinstance(change.get("atomicGroupId"), str)}
    require(not any(change.get("atomicGroupId") in groups for change in additions), "本次候选与旧草稿原子组冲突")
    merged_items = {key: {**item, "changeIds": list(dict.fromkeys(aliases.get(cid, cid)
                                                                for cid in item.get("changeIds", [])))}
                    for key, item in items.items()}
    represented = {cid for item in merged_items.values() for cid in item["changeIds"]}
    for old in previous:
        cid = old["changeId"]
        if cid not in represented:
            key = f"pending:{cid}"
            require(key not in merged_items, f"旧草稿盘点键冲突：{key}")
            merged_items[key] = {"status": "candidate", "evidence": f"保留待审草稿 {pending['id']} 的候选 {cid}",
                                 "changeIds": [cid]}
    request["changes"] = changes
    return merged_items, draft_snapshot(pending)


def finish_without_request(row, reason, status):
    return {"request": None, "review": row["review"],
            "items": {key: dict(item, status=status, evidence=reason, changeIds=[])
                      if item["status"] == "candidate" else item for key, item in row["items"].items()}}


def shared_submission_conflicts(components):
    owners = {}
    for component, row in components.items():
        if row["request"] is None:
            continue
        for change in row["request"]["changes"]:
            kind, operation = change.get("objectType"), change.get("operation")
            if operation in ("UPDATE", "EXPIRE") and kind != "COMPONENT":
                key = ("共享对象", kind, change["objectId"])
            elif operation == "CREATE" and kind == "INTERFACE":
                content = change.get("content")
                if not isinstance(content, dict) or not all(isinstance(content.get(k), str) for k in ("method", "address")):
                    continue
                key = ("共享接口", content["method"].strip().upper(), content["address"].strip())
            elif operation == "CREATE" and kind not in ("COMPONENT", "INTERACTION", "COMPONENT_RELATION"):
                key = ("共享新对象", kind, change["objectId"])
            else:
                continue
            owners.setdefault(key, []).append(component)
    conflicts = {}
    for key, occurrences in owners.items():
        involved = sorted(set(occurrences))
        if len(involved) > 1 or key[0] == "共享接口" and len(occurrences) > 1:
            reason = f"合并旧草稿后本批对象归属冲突：{'/'.join(key)}，涉及 {'、'.join(involved)}"
            for component in involved:
                conflicts.setdefault(component, []).append(reason)
    return {component: "；".join(sorted(reasons)) for component, reasons in conflicts.items()}


def dependency_component_id(component, context, current_id):
    if current_id is None:
        legacy = context.get("legacyContext")
        registered = legacy.get("component") if isinstance(legacy, dict) else None
        if isinstance(registered, dict) and registered.get("componentId") == component:
            return registered.get("id")
    elif formal_id(current_id):
        current = context.get("currentVersion")
        if isinstance(current, dict) and current.get("id") == current_id:
            return current.get("componentId")
    return None


def read_dependency(dependency, contexts):
    component = dependency["componentId"]
    baseline = contexts.get(component)
    context = baseline.get("context") if isinstance(baseline, dict) else None
    if not isinstance(context, dict) or "currentVersionId" not in context:
        return None
    current_id = context["currentVersionId"]
    if dependency["kind"] == "component_id":
        return dependency_component_id(component, context, current_id)
    manifest = context.get("manifest")
    if not formal_id(current_id) or not isinstance(manifest, list):
        return None
    versions = {entry["versionId"] for entry in manifest if isinstance(entry, dict)
                and all(entry.get(key) == dependency[key] for key in ("objectType", "objectId"))
                and formal_id(entry.get("versionId"))}
    return next(iter(versions)) if len(versions) == 1 else None


def deferred_items(components, contexts):
    deferred = []
    for component, row in sorted(components.items()):
        for key, item in sorted(row["items"].items()):
            if "waitFor" not in item:
                continue
            waiting, resolved = [], []
            for dependency in item["waitFor"]:
                value = read_dependency(dependency, contexts)
                if formal_id(value):
                    resolved.append({**dependency, "id": value})
                else:
                    waiting.append(dependency)
            deferred.append({"componentId": component, "item": key, "status": "waiting" if waiting else "ready_to_review",
                             "evidence": item["evidence"], "waitingFor": waiting, "resolved": resolved})
    return deferred


def blocked_row(entry, reason):
    return {"request": None, "validationError": reason,
            "items": {name: {"status": "blocked", "evidence": reason, "changeIds": []}
                      for name in entry["requiredItems"]}}


def validate_change_evidence(component, change):
    label = f"{component}/{change['changeId']}"
    kind, operation, object_id = (change.get(key) for key in ("objectType", "operation", "objectId"))
    require(kind in TYPES and operation in ("CREATE", "UPDATE", "LINK", "UNLINK", "UPGRADE_REFERENCE", "EXPIRE")
            and isinstance(object_id, str) and object_id.strip(), f"{label} 缺少有效对象身份或候选操作")
    evidence = change.get("evidence")
    require(isinstance(evidence, list) and evidence and all(
        isinstance(entry, dict) and entry.get("kind") in ("FACT", "REQUIREMENT", "INFERENCE")
        and all(isinstance(entry.get(key), str) and entry[key].strip() for key in ("source", "excerpt"))
        for entry in evidence), f"{label} 缺少有效候选证据")
    require(change.get("confirmationStatus") != "CONFIRMED" or all(
        entry["kind"] != "INFERENCE" for entry in evidence), f"{label} 推断须保留待确认状态")


def validate_evidence(component, row):
    scans = row.get("scan")
    require(isinstance(scans, dict) and set(scans) == set(SECTIONS), f"{component} 缺少取证范围检查")
    gaps = {key: item["evidence"] for key, item in row["items"].items() if item["status"] == "blocked"}
    for change in row["proposedChanges"]:
        validate_change_evidence(component, change)
    for section, check in scans.items():
        require(isinstance(check, dict) and check.get("status") in ("checked", "blocked")
                and isinstance(check.get("evidence"), str) and check["evidence"].strip(),
                f"{component}/{section} 缺少巡查结果或依据")
        if check["status"] == "blocked":
            item = check.get("item")
            require(isinstance(item, str) and item in gaps, f"{component}/{section} 巡查受阻须指定对应的受阻盘点项")
    return gaps


def review_scope(plan, identity):
    registry = plan["registrySnapshot"]["components"]
    page = {key: identity[key] for key in PAGE_KEYS}
    expected = {entry["componentId"]: entry for entry in scope(identity, plan["root"], plan["registrySnapshot"])}
    original = plan["components"]
    require(isinstance(original, dict) and original.keys() == expected.keys(), "整理清单有遗漏或包含范围外组件")
    require(isinstance(plan["discovery"], dict) and plan["discovery"].keys() == expected.keys()
            and all(isinstance(clues, dict) for clues in plan["discovery"].values()), "线索清单与组件范围不一致")
    return registry, page, expected


def prepare_rows(plan, registry, page, expected):
    rows, automatic = {}, set()
    blocked = {}
    submission_blocked = {}
    created_objects = {}
    for component, original_row in plan["components"].items():
        entry = expected[component]
        try:
            require(not isinstance(original_row, dict) or "validationError" not in original_row,
                    f"{component} 原始盘点不能包含生成的隔离记录")
            expanded, auto = expand_findings({component: original_row}, registry)
            row = expanded[component]
            validate_component(entry, row, plan["discovery"][component], page, registry, offline=True)
            gaps = validate_evidence(component, row)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            reason = f"{component} 盘点校验失败：{exc}"
            submission_blocked[component] = reason
            row = blocked_row(entry, reason)
            blocked[component] = {key: reason for key in row["items"]}
            rows[component] = row
            continue
        rows[component] = row
        automatic.update(auto)
        for change in row["proposedChanges"]:
            label = f"{component}/{change['changeId']}"
            kind, operation, object_id = (change.get(key) for key in ("objectType", "operation", "objectId"))
            if operation == "CREATE" and kind not in ("COMPONENT", "INTERACTION", "COMPONENT_RELATION"):
                object_key = (kind, object_id)
                require(object_key not in created_objects, f"{label} 共享对象已由 {created_objects.get(object_key)} 提议创建")
                created_objects[object_key] = component
        if gaps:
            blocked[component] = gaps
    return rows, automatic, blocked, submission_blocked


def propose_submission(identity, component, row, baseline, *, automatic):
    changes = row["proposedChanges"]
    items = row["items"]
    if not changes:
        return items, None, None
    if isinstance(baseline, dict) and "snapshotError" in baseline:
        raise ValueError(f"{component} 服务快照无法校验：{baseline['snapshotError']}")
    if automatic:
        changes = resolve_component_change(changes, component, baseline)
        if all(change["changeId"] != "finding:COMPONENT" for change in changes):
            items = {**items, "COMPONENT": {**items["COMPONENT"], "status": "unchanged", "changeIds": []}}
            if not changes:
                return items, None, None
    proposed = request_from_context(identity, component, changes, baseline)
    items, pending = preserve_pending_changes(proposed, items, baseline)
    return items, proposed, pending


def submission_rows(plan, identity, expected, contexts, automatic, submission_blocked):
    page = {key: identity[key] for key in PAGE_KEYS}
    registry = plan["registrySnapshot"]["components"]
    rows = plan["components"]
    submitted = {}
    approved_pending = {}
    for component, row in rows.items():
        if "validationError" in row:
            submitted[component] = row
            continue
        try:
            items, proposed, pending = propose_submission(identity, component, row, contexts.get(component),
                                                          automatic=component in automatic)
            result = {"items": items, "review": row["review"], "request": proposed}
            if proposed is not None:
                validate_component(expected[component], result, plan["discovery"][component], page, registry, offline=False)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            reason = str(exc)
            submission_blocked[component] = reason
            submitted[component] = finish_without_request(row, reason, "blocked")
            continue
        if proposed is not None:
            if pending is not None and proposed["changes"] == pending["changes"]:
                submitted[component] = finish_without_request(row, "同一批候选已在待审草稿中", "unchanged")
                continue
            proposed["requestId"] = "local-review-" + digest({key: value for key, value in proposed.items()
                                                             if key != "requestId"})[:32]
            if pending is not None:
                approved_pending[component] = pending
        submitted[component] = result
    for component, reason in shared_submission_conflicts(submitted).items():
        submission_blocked[component] = reason
        submitted[component] = finish_without_request(rows[component], reason, "blocked")
        approved_pending.pop(component, None)
    return submitted, approved_pending


def build_artifact(inventory, identity, documents, sources, contexts):
    require(inventory.get("sourceDigests") == sources
            and inventory.get("sourceDocuments") == [str(path) for path in documents],
            "取证来源已变化，请重新准备材料并复核受影响的条目")
    plan = {key: inventory[key] for key in ("root", "registrySnapshot", "discovery", "components")}
    registry, page, expected = review_scope(plan, identity)
    rows, automatic, blocked, submission_blocked = prepare_rows(plan, registry, page, expected)
    plan["components"] = rows
    coverage_digest = validate(identity, plan, offline=True)
    approved_pending = {}
    if contexts is not None:
        require(isinstance(contexts, dict), "服务基准必须按组件 ID 索引")
        plan["components"], approved_pending = submission_rows(plan, identity, expected, contexts, automatic, submission_blocked)
        coverage_digest = validate(identity, plan)
    artifact = {"mode": "offline" if contexts is None else "submission", "coveragePlan": plan,
                "coverageDigest": coverage_digest, "sourceDigests": sources, "blocked": blocked}
    deferred = deferred_items(rows, contexts or {})
    if deferred:
        artifact["deferred"] = deferred
    if submission_blocked:
        artifact["submissionBlocked"] = submission_blocked
    if contexts is not None:
        artifact["submissionReady"] = sorted(component for component, row in plan["components"].items()
                                            if row["request"] is not None)
    if approved_pending:
        artifact["approvedPending"] = approved_pending
    artifact["reviewDigest"] = digest(artifact)
    return artifact
