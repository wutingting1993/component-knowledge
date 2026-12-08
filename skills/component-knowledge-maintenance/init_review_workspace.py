"""Create a directory for a component knowledge review."""

from pathlib import Path
from tempfile import mkdtemp


def main():
    root = Path.cwd() / ".knowledge"
    root.mkdir(mode=0o700, exist_ok=True)
    directory = Path(mkdtemp(prefix="run-", dir=root))
    (directory / "tasks").mkdir()
    (directory / "mcp").mkdir()
    print(directory)


if __name__ == "__main__":
    main()
