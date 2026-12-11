"""Create a directory for a component knowledge review."""

from pathlib import Path
from shutil import copyfile
from tempfile import mkdtemp


def main():
    progress_template = Path(__file__).resolve().parents[1] / "references" / "progress-template.md"
    root = Path.cwd() / ".knowledge"
    root.mkdir(mode=0o700, exist_ok=True)
    directory = Path(mkdtemp(prefix="run-", dir=root))
    (directory / "tasks").mkdir()
    (directory / "mcp").mkdir()
    copyfile(progress_template, directory / "progress.md")
    print(directory)


if __name__ == "__main__":
    main()
