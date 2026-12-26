"""Audit numbered VFX renders without reading pixel data. Python 3.10+."""
import argparse
import json
import re
import sys
from pathlib import Path

EXTENSIONS = {"exr", "dpx", "png", "tif", "tiff", "jpeg", "jpg", "tga", "bmp", "webp"}
FRAME = re.compile(r"(.*?)([0-9]+)\.([^.]+)$", re.DOTALL)


def gaps(numbers, start, end):
    """Find inclusive missing intervals without expanding large ranges."""
    cursor = start
    for n in numbers:
        if start <= n <= end:
            if n > cursor:
                yield [cursor, n - 1]
            cursor = n + 1
    if cursor <= end:
        yield [cursor, end]


def audit(folder, start=None, end=None, recursive=False, prefix=None, extensions=None):
    allowed = EXTENSIONS if extensions is None else {x.lower().lstrip(".") for x in extensions}
    if not allowed or not allowed <= EXTENSIONS:
        raise ValueError("unknown or empty image extension")
    if start is not None and end is not None and start > end:
        raise ValueError("start must not exceed end")
    groups = {}
    pending = [Path(folder)]
    while pending:
        directory = pending.pop()
        for file in directory.iterdir():
            if file.is_symlink():
                continue
            if recursive and file.is_dir():
                pending.append(file)
                continue
            match = FRAME.fullmatch(file.name)
            if not match or not file.is_file():
                continue
            stem, digits, ext = match.groups()
            if ext.lower() not in allowed or (prefix is not None and prefix != stem):
                continue
            key = (directory.relative_to(folder).as_posix(), stem, ext.lower())
            entry = (file.name, digits, file.stat().st_size)
            groups.setdefault(key, {}).setdefault(int(digits), []).append(entry)
    result = []
    for (directory, stem, ext), frames in sorted(groups.items()):
        ids = sorted(frames)
        first = ids[0] if start is None else start
        last = ids[-1] if end is None else end
        files = sorted(item for items in frames.values() for item in items)
        # A run crossing 9999 -> 10000 can still use four-digit minimum width.
        width = min(len(digits) for _, digits, _ in files)
        missing = list(gaps(ids, first, last))
        issues = {
            "missing": missing,
            "outside": [i for i in ids if not first <= i <= last],
            "duplicates": {str(i): sorted(x[0] for x in frames[i])
                           for i in ids if len(frames[i]) > 1},
            "empty": [name for name, _, size in files if size == 0],
            "padding": [name for name, digits, _ in files
                        if str(int(digits)).zfill(width) != digits],
        }
        result.append(dict(directory=directory, prefix=stem, extension=ext,
                           files=len(files), observed=[ids[0], ids[-1]],
                           missing_count=sum(b - a + 1 for a, b in missing),
                           issues=issues, ok=not any(issues.values())))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--start", type=int, help="first expected frame, inclusive")
    parser.add_argument("--end", type=int, help="last expected frame, inclusive")
    parser.add_argument("--prefix", help="exact text before the frame number")
    parser.add_argument("--ext", action="append", help="include only this image type (repeatable)")
    parser.add_argument("-r", "--recursive", action="store_true")
    parser.add_argument("--json", action="store_true", help="emit machine-readable report")
    args = parser.parse_args(argv)
    if any(v is not None and v < 0 for v in (args.start, args.end)):
        parser.error("frame numbers must be nonnegative")
    try:
        rows = audit(args.folder, args.start, args.end, args.recursive, args.prefix, args.ext)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    ok = bool(rows) and all(row["ok"] for row in rows)
    if args.json:
        print(json.dumps({"ok": ok, "sequences": rows}, indent=2))
    elif not rows:
        print("No numbered images found.", file=sys.stderr)
    else:
        for row in rows:
            label = "{directory}/{prefix}#.{extension}".format(**row)
            print("PASS" if row["ok"] else "FAIL", label, row["files"], "files")
            for name, values in row["issues"].items():
                if values:
                    print("  ", name, json.dumps(values))
    return 0 if ok else (1 if rows else 2)


if __name__ == "__main__":
    sys.exit(main())
