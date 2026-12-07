"""Locate project files without opening unrelated content."""
import os
from pathlib import Path

from coverage_check import require


IGNORED = {".git", ".idea", ".vscode", "node_modules", "dist", "target", "logs", "cache", "tmp", "__pycache__"}


def project_files(roots, *, scratch=False):
    for root in sorted({root.resolve() for root in roots}):
        require(root.is_dir(), f"项目根目录无效：{root}")
        for directory, folders, files in os.walk(root):
            path = Path(directory)
            exclude = IGNORED | ({"issues"} if scratch and ".scratch" in path.parts else set())
            if not scratch:
                exclude = exclude | {".scratch"}
            folders[:] = sorted(set(folders) - exclude)
            for name in sorted(files):
                candidate = path / name
                if not candidate.is_symlink():
                    yield candidate


def unique_file(matches, label):
    paths = sorted(set(matches))
    require(len(paths) == 1, f"{label} " + ("存在多个候选：" + "、".join(map(str, paths)) if paths else "未找到"))
    return paths[0]


def locate_file(value, roots, files, label):
    path = Path(value).expanduser()
    if path.is_absolute() or (path.parent != Path(".") and path.is_file()):
        require(path.is_file(), f"{label} 不存在：{path}")
        return path
    if path.parent != Path("."):
        matches = [root / path for root in roots if (root / path).is_file()]
    else:
        matches = [file for file in files if file.name == path.name]
        if not matches and path.is_file():
            return path
    return unique_file(matches, f"{label} {value}")
