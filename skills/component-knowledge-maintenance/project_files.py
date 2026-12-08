"""Locate project files without opening unrelated content."""
import os
from pathlib import Path

from coverage_check import require


IGNORED = {".git", ".idea", ".vscode", ".knowledge", "node_modules", "dist", "target", "logs", "cache", "tmp", "__pycache__"}


def verify_page_file(frontend_root, page_path):
    root = Path(frontend_root).expanduser()
    require(root.is_absolute() and root.is_dir(), "frontendRoot 必须是 MCP 可访问的前端项目根目录绝对路径")
    root = root.resolve()
    relative = Path(page_path)
    require(not relative.is_absolute() and relative.as_posix() == page_path
            and ".." not in relative.parts and "\\" not in page_path,
            "pagePath 必须是相对前端项目根目录的页面入口文件路径")
    candidate = root / relative
    resolved = candidate.resolve()
    require(root in resolved.parents, f"页面入口不在前端项目内：{page_path}")
    require(candidate.is_file(), f"页面入口不存在或不是文件：{page_path}")
    require(candidate == resolved, f"pagePath 须使用页面文件的实际相对路径：{resolved.relative_to(root).as_posix()}")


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
