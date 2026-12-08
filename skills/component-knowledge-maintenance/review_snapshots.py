"""Keep complete MCP reads on disk and expose bounded JSON fragments."""

import json
import os
from pathlib import Path
import re
import secrets
import stat
import tempfile

from review_inventory import digest

MAX_RESULT_BYTES = 4_000
_directory = None
_SUMMARY_KEYS = (
    "currentVersionId", "sourceRevision", "registrationObjectId", "pendingDraftIds",
    "id", "draftId", "revision", "status", "origin", "baseVersionId",
)


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def read_result(value):
    return {"content": [{"type": "text", "text": encode(value)}], "isError": False}


def fits(value):
    return len(json.dumps(read_result(value), ensure_ascii=False).encode("utf-8")) <= MAX_RESULT_BYTES


def save(tool, arguments, data, review_run_id):
    global _directory
    if _directory is None:
        _directory = tempfile.TemporaryDirectory(prefix="component-knowledge-")
    snapshot_id = secrets.token_hex(16)
    path = Path(_directory.name) / f"{snapshot_id}.json"
    snapshot = {"reviewRunId": review_run_id, "tool": tool, "arguments": arguments, "data": data}
    with path.open("x", encoding="utf-8") as target:
        json.dump(snapshot, target, ensure_ascii=False)
    result = {"snapshotId": snapshot_id, "artifactPath": str(path)}
    if tool == "read_component_knowledge":
        result["submissionPath"] = str(path.with_suffix(".submission.json"))
    if not fits(result):
        raise ValueError("知识快照的产物路径超出返回预算")
    if isinstance(data, dict):
        result["summary"] = {}
        for key in _SUMMARY_KEYS:
            if key in data:
                result["summary"][key] = data[key]
                if not fits(result):
                    result["summary"].pop(key)
        if isinstance(data.get("manifest"), list):
            result["manifestCount"] = len(data["manifest"])
            if not fits(result):
                result.pop("manifestCount")
    return result


def section_at(data, section):
    for key in section:
        if isinstance(data, dict) and key in data:
            data = data[key]
        elif isinstance(data, list) and key.isascii() and key.isdecimal() and len(key) <= 12:
            index = int(key)
            if index >= len(data):
                raise ValueError("快照片段路径超出数组范围")
            data = data[index]
        else:
            raise ValueError("快照片段路径不存在")
    return data


def load(snapshot_id, review_run_id):
    if not _directory or not re.fullmatch(r"[0-9a-f]{32}", snapshot_id):
        raise ValueError("知识快照无效，请重新读取基准")
    path = Path(_directory.name) / f"{snapshot_id}.json"
    try:
        with path.open(encoding="utf-8") as source:
            snapshot = json.load(source)
    except FileNotFoundError as cause:
        raise ValueError("知识快照已失效，请重新读取基准") from cause
    if snapshot["reviewRunId"] != review_run_id:
        raise ValueError("知识快照与当前整理任务不匹配")
    return path, snapshot


def submission(snapshot_id, review_run_id):
    path, snapshot = load(snapshot_id, review_run_id)
    if snapshot["tool"] != "read_component_knowledge":
        raise ValueError("提交产物必须关联组件知识基准快照")
    try:
        fd = os.open(path.with_suffix(".submission.json"), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, encoding="utf-8") as source:
            if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                raise ValueError("提交产物必须是普通文件")
            artifact = json.load(source)
    except OSError as cause:
        raise ValueError("无法读取本次整理的提交产物") from cause
    if (not isinstance(artifact, dict) or artifact.get("mode") != "submission"
            or not isinstance(artifact.get("coveragePlan"), dict)
            or not isinstance(artifact.get("sourceDigests"), dict)
            or not isinstance(artifact.get("submissionReady"), list)):
        raise ValueError("缺少脚本生成的完整提交产物")
    review_digest = artifact.pop("reviewDigest", None)
    if review_digest != digest(artifact):
        raise ValueError("提交产物与 reviewDigest 不一致")
    return snapshot, artifact, review_digest


def read(snapshot_id, review_run_id, section, offset):
    _, snapshot = load(snapshot_id, review_run_id)
    encoded = encode(section_at(snapshot["data"], section))
    if offset >= len(encoded):
        raise ValueError("快照续读位置超出范围")

    def fragment(end):
        return {"jsonFragment": encoded[offset:end], "nextOffset": end if end < len(encoded) else None}

    low, high = offset + 1, min(len(encoded), offset + MAX_RESULT_BYTES)
    while low < high:
        middle = (low + high + 1) // 2
        if fits(fragment(middle)):
            low = middle
        else:
            high = middle - 1
    return fragment(low)
