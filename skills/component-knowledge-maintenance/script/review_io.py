"""Read and write review artifacts independently of the shell code page."""

import json
import os
from tempfile import NamedTemporaryFile
from pathlib import Path


def utf8_text(path, data):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path} 不是有效的 UTF-8（字节 {exc.start}），请确认源文件编码后重试") from exc


def parse_json(path, text, object_pairs_hook=None):
    try:
        return json.loads(text, object_pairs_hook=object_pairs_hook)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}:{exc.lineno}:{exc.colno} JSON 无效：{exc.msg}") from exc


def read_json(path):
    return parse_json(path, utf8_text(path, path.read_bytes()))


def write_json(path, value):
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", delete=False, dir=path.parent) as handle:
            temporary = Path(handle.name)
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
