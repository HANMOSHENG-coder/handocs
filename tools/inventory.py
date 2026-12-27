"""Read-only PDF inventory for a trusted local folder on macOS or Linux.

python3 -B tools/inventory.py INPUT OUTPUT

Requires pypdf. This tool counts pages, never extracts text, and has no upload
or order step. The resulting JSON contains relative names and should stay local.
"""
import argparse
import json
import logging
import os
from pathlib import Path
import stat
import sys
from contextlib import contextmanager

from pypdf import PdfReader


LIMIT = 512 * 1024 * 1024
MAX_PAGES = 1000
FILENAME = "handocs-manifest.json"
SCHEMA = "handocs.inventory.v1"


@contextmanager
def directory(path, *, source=None):
    """Walk by descriptor, creating missing output directories outside the input."""
    path = Path(path).expanduser().absolute()
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(path.anchor, flags)
    try:
        for part in path.parts[1:]:
            if source is not None and os.path.samestat(source, os.fstat(fd)):
                raise ValueError("输出目录必须在资料目录之外。")
            try:
                child = os.open(part, flags, dir_fd=fd)
            except FileNotFoundError:
                if source is None:
                    raise
                os.mkdir(part, 0o700, dir_fd=fd)
                child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        if source is not None and os.path.samestat(source, os.fstat(fd)):
            raise ValueError("输出目录必须在资料目录之外。")
        yield fd
    finally:
        os.close(fd)


def inspect_pdf(folder, name, info):
    if info.st_size > LIMIT:
        return None, "too_large"
    if not info.st_size:
        return 0, "empty"
    try:
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(name, flags, dir_fd=folder), "rb") as file:
            if not os.path.samestat(info, os.fstat(file.fileno())):
                return None, "unreadable"
            reader = PdfReader(file, strict=True)
            if reader.is_encrypted:
                return None, "encrypted"
            count = len(reader.pages)
            end = os.fstat(file.fileno())
            if (info.st_size, info.st_mtime_ns) != (end.st_size, end.st_mtime_ns):
                return None, "unreadable"
    except Exception:
        # Parser failures can contain PDF fragments. Do not copy them to the manifest.
        return None, "unreadable"
    if count == 0:
        return 0, "empty"
    return count, "too_many_pages" if count > MAX_PAGES else "ready"


def walk(folder, files, prefix=""):
    skipped = 0
    for name in sorted(os.listdir(folder)):
        relative = prefix + name
        try:
            relative.encode("utf-8")
            info = os.stat(name, dir_fd=folder, follow_symlinks=False)
            if stat.S_ISDIR(info.st_mode):
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=folder)
                try:
                    skipped += walk(child, files, relative + "/")
                finally:
                    os.close(child)
            elif not stat.S_ISREG(info.st_mode):
                skipped += 1
            elif name.lower().endswith(".pdf"):
                pages, status = inspect_pdf(folder, name, info)
                files.append(dict(path=relative, pages=pages, bytes=info.st_size,
                                  status=status))
        except (OSError, UnicodeError):
            skipped += 1
    return skipped


def inventory(input_dir, output_dir):
    if os.name != "posix":
        raise ValueError("当前版本只支持 macOS 和 Linux。")
    with directory(input_dir) as root, directory(output_dir, source=os.fstat(root)) as out:
        if FILENAME in os.listdir(out):
            raise FileExistsError(FILENAME)
        files = []
        skipped = walk(root, files)
        manifest = dict(schema=SCHEMA, files=files, skipped=skipped)
        data = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
        fd = os.open(FILENAME, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=out)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(data)
    return manifest


def main():
    parser = argparse.ArgumentParser(description="只读清点本地 PDF 页数，不提取正文或上传。")
    parser.add_argument("input", help="资料目录，请指定真实路径，不使用符号链接")
    parser.add_argument("output", help="独立输出目录，不能位于资料目录内")
    args = parser.parse_args()
    logging.getLogger("pypdf").setLevel(logging.CRITICAL + 1)
    try:
        result = inventory(args.input, args.output)
    except FileExistsError:
        parser.exit(1, "输出文件已存在。请另选目录，原清单未被覆盖。\n")
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    except OSError as error:
        parser.exit(1, f"无法完成清点，请检查路径、权限、符号链接和可用空间（{error.errno}）。\n")
    files = result["files"]
    ready = [row for row in files if row["status"] == "ready"]
    print(f"已生成 {FILENAME}，含相对文件名，请在本机保管。")
    print(f"共 {len(files)} 份 PDF，可安排 {len(ready)} 份，合计 "
          f"{sum(row['pages'] for row in ready)} 页。需检查 {len(files) - len(ready)} 份。")
    if result["skipped"]:
        print(f"已跳过 {result['skipped']} 个目录或条目（无权限、链接或特殊文件），"
              "清单可能不完整。", file=sys.stderr)


if __name__ == "__main__":
    main()
