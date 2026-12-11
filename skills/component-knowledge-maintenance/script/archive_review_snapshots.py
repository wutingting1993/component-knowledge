"""Archive bounded MCP responses and rebuild the component baseline index."""

import argparse
import json
from pathlib import Path
import re
import sys

from coverage_check import PAGE_KEYS, require
from review_io import read_json, write_json


def response_descriptor(path):
    value = read_json(path)
    if isinstance(value, dict) and "result" in value:
        value = value["result"]
    if isinstance(value, dict) and "content" in value:
        content = value["content"]
        require(not value.get("isError") and isinstance(content, list) and len(content) == 1
                and isinstance(content[0], dict) and isinstance(content[0].get("text"), str),
                f"{path} 不是成功的 MCP 快照响应")
        value = json.loads(content[0]["text"])
    require(isinstance(value, dict), f"{path} 缺少 MCP 快照描述")
    return value


def archive(run, descriptor, identity, records):
    snapshot_id = descriptor.get("snapshotId")
    require(isinstance(snapshot_id, str) and re.fullmatch(r"[0-9a-f]{32}", snapshot_id),
            "快照缺少有效的 snapshotId")
    source = descriptor.get("artifactPath")
    require(isinstance(source, str) and Path(source).is_absolute()
            and Path(source).name == f"{snapshot_id}.json", f"{snapshot_id} 的 artifactPath 无效")
    relative_path = f"mcp/{snapshot_id}.json"
    local = run / relative_path
    snapshot = read_json(local if local.is_file() else Path(source))
    require(isinstance(snapshot, dict) and snapshot.get("reviewRunId") == run.name
            and isinstance(snapshot.get("tool"), str) and isinstance(snapshot.get("arguments"), dict),
            f"{snapshot_id} 的快照封装或 reviewRunId 不匹配")
    tool, arguments, data = snapshot["tool"], snapshot["arguments"], snapshot.get("data")
    scope_keys = tuple(key for key in PAGE_KEYS if key != "pagePath")
    require(all(arguments.get(key) == identity[key] for key in scope_keys)
            and ("pagePath" not in arguments or arguments["pagePath"] == identity["pagePath"]),
            f"{snapshot_id} 的项目或页面不匹配")
    record = {"tool": tool, "localPath": relative_path, "artifactPath": source}
    if tool == "read_component_knowledge":
        require(isinstance(data, dict) and "currentVersionId" in data
                and arguments.get("pagePath") == identity["pagePath"]
                and isinstance(arguments.get("componentId"), str),
                f"{snapshot_id} 缺少组件基准或页面身份")
        record["componentId"] = arguments["componentId"]
        record["pendingDraftIds"] = data.get("pendingDraftIds")
        record["missingInitialInterfaces"] = (data["currentVersionId"] is None
                                              and not isinstance(arguments.get("interfaces"), list))
        submission = descriptor.get("submissionPath")
        require(isinstance(submission, str) and Path(submission) == Path(source).with_suffix(".submission.json"),
                f"{snapshot_id} 缺少匹配的 submissionPath")
        record["submissionPath"] = submission
    elif tool == "read_knowledge_draft":
        require(isinstance(data, dict) and isinstance(data.get("id"), str)
                and arguments.get("draftId") == data["id"], f"{snapshot_id} 的草稿 ID 不匹配")
        record["draftId"] = data["id"]
    if not local.is_file():
        write_json(local, snapshot)
    records.setdefault(snapshot_id, record)
    if tool == "register_page_components":
        require(isinstance(data, dict) and isinstance(data.get("baselines", {}), dict),
                f"{snapshot_id} 缺少组件登记结果")
        for component, baseline in data.get("baselines", {}).items():
            require(isinstance(baseline, dict), f"{component} 缺少基准描述")
            archive(run, baseline, identity, records)
            saved = records[baseline["snapshotId"]]
            require(saved.get("tool") == "read_component_knowledge" and saved.get("componentId") == component,
                    f"{component} 的登记基准身份不匹配")


def update_contexts(run, records):
    path = run / "contexts.json"
    contexts = read_json(path) if path.is_file() else {}
    require(isinstance(contexts, dict), "contexts.json 必须按组件 ID 索引")
    drafts = {record["draftId"]: record["localPath"] for record in records.values() if "draftId" in record}
    baselines = {record["componentId"]: record for record in records.values()
                 if record["tool"] == "read_component_knowledge"}
    warnings = {}
    for component, record in baselines.items():
        row = {"contextSnapshot": record["localPath"]}
        if record["missingInitialInterfaces"]:
            warnings.setdefault(component, []).append("首次基线缺少有序 interfaces；确认无接口时用 [] 重新读取")
        pending = record["pendingDraftIds"]
        if isinstance(pending, list) and len(pending) == 1:
            if pending[0] in drafts:
                row["pendingSnapshot"] = drafts[pending[0]]
            else:
                warnings.setdefault(component, []).append(f"尚未归档待审草稿 {pending[0]}")
        contexts[component] = row
    write_json(path, contexts)
    return warnings


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="strict", newline="\n")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace", newline="\n")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--knowledge-dir", type=Path, required=True)
    parser.add_argument("--response", type=Path, action="append", default=[],
                        help="UTF-8 JSON tool response or decoded snapshot descriptor; repeat as needed")
    args = parser.parse_args()
    run = args.knowledge_dir.resolve()
    index_path = run / "mcp" / "index.json"
    try:
        registry = read_json(run / "registry.json")
        identity = registry["registrySnapshot"]["pageIdentity"]
        require((run / "progress.md").is_file() and index_path.parent.is_dir(), "请先初始化本轮产物目录")
        require(args.response or index_path.is_file(), "缺少快照索引，请用 --response 归档本轮 MCP 返回")
        index = read_json(index_path) if index_path.is_file() else {"reviewRunId": run.name, "snapshots": {}}
        require(index["reviewRunId"] == run.name, "快照索引与本轮任务不匹配")
        records = index["snapshots"]
        for response in args.response:
            archive(run, response_descriptor(response), identity, records)
            write_json(index_path, index)
        warnings = update_contexts(run, records)
    except (KeyError, OSError, TypeError, ValueError) as cause:
        parser.error(str(cause))
    print(json.dumps({"index": str(index_path), "contexts": str(run / "contexts.json"),
                      "snapshotCount": len(records), "warnings": warnings}, ensure_ascii=False))


if __name__ == "__main__":
    main()
