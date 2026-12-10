"""Expand concise review findings into the existing inventory format."""
from copy import deepcopy

from coverage_check import TYPES, formal_id, require


def component_change(component, name, fields, evidence):
    return {"changeId": "finding:COMPONENT", "operation": "CREATE", "objectType": "COMPONENT",
            "objectId": "new:component", "baseObjectVersionId": None, "targetVersionId": None,
            "content": {"componentId": component, "name": name, "description": fields["behavior"],
                        "details": dict.fromkeys(("accepts", "presents", "behaviors", "stateFlows"))},
            "confirmationStatus": "PENDING", "evidence": [evidence], "atomicGroupId": None}


def summarize_finding(finding, label):
    evidence = finding.get("evidence")
    require(isinstance(evidence, dict) and evidence.get("kind") in ("FACT", "REQUIREMENT", "INFERENCE")
            and all(isinstance(evidence.get(field), str) and evidence[field].strip() for field in ("source", "excerpt")),
            f"{label} 缺少源码位置、证据摘录或类型")
    summary = [evidence["source"], evidence["excerpt"]]
    for field in ("behavior", "difference", "gap"):
        text = finding.get(field)
        require(text is None or isinstance(text, str) and text.strip(), f"{label}/{field} 须为非空文本")
        if text:
            summary.append(text)
    return evidence, "；".join(summary)


def build_finding_change(component, key, finding, evidence, registry):
    label = f"{component}/{key}"
    require(finding.get("behavior") and finding.get("difference") and finding.get("gap") is None,
            f"{label} 候选须填写现行行为及差异，存在缺口时标为受阻")
    if key == "COMPONENT" and "change" not in finding:
        require(evidence["kind"] == "FACT", f"{label} 组件现行行为须有事实证据")
        return component_change(component, registry[component]["name"], finding, evidence), True
    details = finding.get("change")
    require(isinstance(details, dict), f"{label} 须提供对象操作及正文 change")
    kind = key if key in TYPES else "INTERFACE" if key.startswith(("direct:", "upstream:")) else None
    require(kind is None or details.get("objectType", kind) == kind, f"{label} 候选对象类型与盘点键不符")
    return {"baseObjectVersionId": None, "targetVersionId": None, "content": None,
            "atomicGroupId": None, "confirmationStatus": "PENDING", "objectType": kind,
            **details, "changeId": f"finding:{key}", "evidence": [evidence]}, False


def index_interface_fields(fields, prefix, by_path):
    require(isinstance(fields, list), f"{prefix} 接口字段须为数组")
    for field in fields:
        require(isinstance(field, dict) and isinstance(field.get("path"), str), f"{prefix} 接口字段缺少 path")
        path = f"{prefix}.{field['path']}"
        by_path.setdefault(path, []).append(field)
        index_interface_fields(field.get("children", []), prefix, by_path)


def reuse_interface_field_facts(review, content):
    by_path = {}
    for group in content.get("inputs", []):
        index_interface_fields(group["fields"], f"request.{group['location']}", by_path)
        index_interface_fields(group["fields"], "request", by_path)
    index_interface_fields(content.get("outputs", []), "response.data", by_path)
    for path, record in review["fields"].items():
        matches = by_path.get(path, [])
        if len(matches) == 1 and not record.get("gap") and record["codeCheck"].get("status") != "excluded":
            for field in ("type", "required", "nullable", "meaning"):
                if field in matches[0]:
                    record.setdefault(field, matches[0][field])


def apply_finding(component, key, finding, row, registry):
    label = f"{component}/{key}"
    item = row["items"].get(key, {})
    require(item.get("status") is None, f"{label} 已有详细盘点结论，请选用一种填写方式")
    require(isinstance(finding, dict), f"{label} 结论格式无效")
    status = finding.get("disposition")
    require(status in ("candidate", "unchanged", "inapplicable", "blocked"), f"{label} 缺少处置结论")
    evidence, summary = summarize_finding(finding, label)
    change_ids = []
    automatic = False
    if status == "candidate":
        change, automatic = build_finding_change(component, key, finding, evidence, registry)
        row["proposedChanges"].append(change)
        change_ids.append(change["changeId"])
        interface = row["review"].get("interfaces", {}).get(key)
        if interface is not None and change.get("operation") in ("CREATE", "UPDATE") and isinstance(change.get("content"), dict):
            reuse_interface_field_facts(interface, change["content"])
    elif status == "blocked":
        require(bool(finding.get("gap")), f"{label} 受阻结论须填写缺口或等待条件")
    new_item = {"status": status, "evidence": summary, "changeIds": change_ids}
    if "waitFor" in finding:
        new_item["waitFor"] = finding["waitFor"]
    row["items"][key] = new_item
    if key == "INTERACTION" and "directions" in finding:
        row["review"]["directions"] = finding["directions"]
    return automatic


def complete_scan(row, findings):
    for section, keys in {"metrics": ("KNOWLEDGE",), "interactions": ("INTERACTION", "COMPONENT_RELATION"),
                          "interfaces": ("INTERFACE",)}.items():
        scan = row["scan"][section]
        if scan["status"] is not None or not all(key in findings for key in keys):
            continue
        affected = [key for key in keys if row["items"][key]["status"] == "blocked"]
        if affected:
            scan.update(status="blocked", item=affected[0], evidence=row["items"][affected[0]]["evidence"])
        else:
            scan.update(status="checked", evidence="；".join(row["items"][key]["evidence"] for key in keys))


def expand_findings(components, registry):
    require(isinstance(components, dict), "盘点记录缺少组件清单")
    expanded = dict(components)
    automatic = set()
    for component, original in components.items():
        require(isinstance(original, dict), f"{component} 盘点记录无效")
        if "findings" not in original:
            continue
        require(component in registry, f"{component} 不在当前页面快照")
        require(all(isinstance(original.get(key), dict) for key in ("items", "scan", "review"))
                and isinstance(original.get("proposedChanges"), list), f"{component} 缺少脚本生成的盘点模板")
        findings = original["findings"]
        require(isinstance(findings, dict), f"{component}/findings 必须是按盘点键索引的对象")
        if not findings:
            expanded[component] = {key: value for key, value in original.items() if key != "findings"}
            continue
        row = deepcopy(original)
        for key, finding in findings.items():
            if apply_finding(component, key, finding, row, registry):
                automatic.add(component)
        complete_scan(row, findings)
        row.pop("findings")
        expanded[component] = row
    return expanded, automatic


def reuse_pending_component_change(changes, component, pending, registered, proposed):
    prior = pending.get("changes") if isinstance(pending, dict) else None
    require(isinstance(prior, list),
            f"{component} 已登记但无正式版本，须提供已核对的组件对象及完整候选正文")
    matches = [change for change in prior if isinstance(change, dict) and change.get("objectType") == "COMPONENT"
               and change.get("objectId") == registered["id"] and change.get("operation") == "UPDATE"]
    require(len(matches) == 1 and isinstance(matches[0].get("content"), dict),
            f"{component} 无法从待审草稿确认首次组件候选")
    require(matches[0]["content"].get("componentId") == component
            and matches[0]["content"].get("description") == proposed["content"]["description"],
            f"{component} 首次待审草稿中的组件说明与本次结论冲突")
    return [{**matches[0], "changeId": change["changeId"]} if change == proposed else change for change in changes]


def initial_component_content(proposed, registered, details):
    fields = proposed["details"]
    return {**proposed, "name": registered.get("name") or proposed["name"],
            "details": {key: details.get(key) for key in fields} if isinstance(details, dict) else fields}


def resolve_initial_component_change(changes, component, context, baseline):
    if context.get("registrationObjectId") == "new:component":
        return changes
    legacy = context.get("legacyContext")
    registered = legacy.get("component") if isinstance(legacy, dict) else None
    require(isinstance(registered, dict) and registered.get("componentId") == component
            and formal_id(registered.get("id")), f"{component} 缺少已登记组件身份")
    proposed = next(change for change in changes if change["changeId"] == "finding:COMPONENT")
    if context.get("pendingDraftIds") != []:
        return reuse_pending_component_change(changes, component, baseline.get("pending"), registered, proposed)
    if registered.get("description") == proposed["content"]["description"]:
        return [change for change in changes if change != proposed]
    content = initial_component_content(proposed["content"], registered, legacy.get("componentDetails"))
    return [{**change, "operation": "UPDATE", "objectId": registered["id"], "content": content}
            if change == proposed else change for change in changes]


def published_component_baseline(component, context):
    manifest = context.get("manifest")
    objects = context.get("objects")
    require(isinstance(manifest, list) and isinstance(objects, list), f"{component} 缺少已发布组件正文")
    versions = [entry for entry in manifest if isinstance(entry, dict) and entry.get("objectType") == "COMPONENT"
                and formal_id(entry.get("objectId")) and formal_id(entry.get("versionId"))]
    require(len(versions) == 1, f"{component} 当前清单中的组件正文不唯一")
    entry = versions[0]
    matches = [obj["content"] for obj in objects if isinstance(obj, dict) and obj.get("id") == entry["versionId"]
               and obj.get("objectId") == entry["objectId"] and obj.get("objectType") == "COMPONENT"
               and isinstance(obj.get("content"), dict) and obj["content"].get("componentId") == component]
    require(len(matches) == 1 and isinstance(matches[0].get("details"), dict), f"{component} 缺少已发布组件正文")
    return entry, matches[0]


def resolve_component_change(changes, component, baseline):
    context = baseline.get("context") if isinstance(baseline, dict) else None
    require(isinstance(context, dict) and "currentVersionId" in context, f"{component} 缺少服务基准")
    if context["currentVersionId"] is None:
        return resolve_initial_component_change(changes, component, context, baseline)
    entry, content = published_component_baseline(component, context)
    proposed = next(change for change in changes if change["changeId"] == "finding:COMPONENT")
    description = proposed["content"]["description"]
    if description == content.get("description"):
        return [change for change in changes if change != proposed]
    return [{**change, "operation": "UPDATE", "objectId": entry["objectId"],
             "baseObjectVersionId": entry["versionId"], "content": {**content, "description": description}}
            if change == proposed else change for change in changes]
