"""Version-checked line edits for a coding agent's workspace."""
import argparse
import hashlib
import os
import re
import stat
import tempfile
from pathlib import Path


def snapshot(path):
    data = path.read_bytes()
    return hashlib.sha256(data).hexdigest(), data.decode("utf-8").splitlines(keepends=True)


def replace(path, expected, first, last, replacement):
    current, lines = snapshot(path)
    if current != expected:
        raise ValueError("stale snapshot; read the file again")
    if not 1 <= first <= last <= len(lines):
        raise ValueError("invalid line range")
    if "\n" in replacement or "\r" in replacement:
        raise ValueError("replacement must be one line")
    ending = re.search(r"\r?\n$", lines[last - 1])
    lines[first - 1:last] = [replacement + (ending[0] if ending else "")]
    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write("".join(lines).encode("utf-8"))
            stream.close()
            temporary.chmod(mode)
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(prog="guarded-edit")
    commands = parser.add_subparsers(dest="command", required=True)
    read = commands.add_parser("read")
    read.add_argument("path", type=Path)
    edit = commands.add_parser("replace")
    edit.add_argument("path", type=Path)
    edit.add_argument("version")
    edit.add_argument("first", type=int)
    edit.add_argument("last", type=int)
    edit.add_argument("replacement")
    args = parser.parse_args()
    path = args.path.resolve()
    if not path.is_relative_to(Path.cwd()) or not path.is_file():
        parser.exit(2, "Expected a workspace file\n")
    try:
        if args.command == "read":
            version, lines = snapshot(path)
            print(f"version {version}")
            for number, line in enumerate(lines, 1):
                print(f"{number} | {line.rstrip(chr(10)).rstrip(chr(13))}")
        else:
            replace(path, args.version, args.first, args.last, args.replacement)
    except (OSError, ValueError) as error:
        parser.exit(2, f"guarded-edit: {error}\n")


if __name__ == "__main__":
    main()
