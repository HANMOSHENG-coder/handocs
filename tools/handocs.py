"""Offline HanDocs CLI for trusted inputs. Python 3.11 + pypdf on macOS/Linux.

Keep inventory.py alongside this script. No OCR, network, submission, or execution
of input files. Manifest checks protect against mix-ups, not a forged source.
"""
import argparse
import csv
import hashlib
import io
import json
import logging
import os
from pathlib import Path
import re
import stat
import struct
import sys
import zipfile
import zlib
from contextlib import contextmanager, suppress

from pypdf import PdfReader

from inventory import FILENAME, LIMIT, MAX_PAGES, SCHEMA, directory, walk


MIB = 1 << 20
MAX_TOTAL = 2048 * MIB
MAX_FILES = 100_000
ORDER = re.compile(r"[A-F0-9]{10}(?:[A-F0-9]{6})?")
INVALID = "交付格式或内容不完整，请检查清单、文件大小和 SHA-256。"


class Rejected(ValueError):
    """Only these fixed messages can be shared with the calling agent."""


def require(ok, message=INVALID):
    if not ok:
        raise Rejected(message)


def safe_path(name):
    require(isinstance(name, str) and len(name) <= 4096 and
            not re.search(r"(^[a-z]:|[\\\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069])", name, re.I)
            and all(part not in ("", ".", "..") for part in name.split("/")),
            "文件名含不安全路径或特殊字符，请核对后重试。")


@contextmanager
def regular(folder, name):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(name, flags, dir_fd=folder), "rb") as src:
        info = os.fstat(src.fileno())
        require(stat.S_ISREG(info.st_mode), "请输入普通文件，不接受链接或特殊设备。")
        yield src
        end = os.fstat(src.fileno())
        require((info.st_size, info.st_mtime_ns) == (end.st_size, end.st_mtime_ns),
                "读取时源文件发生变化，请重新运行。")


class Output:
    """Exclusive writes under a pinned directory. Commit index.md last."""
    def __init__(self, folder):
        self.folder = folder
        self.created = []

    @contextmanager
    def parent(self, path, *, create=False):
        fd = os.dup(self.folder)
        prefix = ""
        try:
            for component in path.split("/")[:-1]:
                prefix += component + "/"
                if create:
                    try:
                        os.mkdir(component, 0o700, dir_fd=fd)
                    except FileExistsError:
                        pass
                    else:
                        self.created.append((prefix[:-1], os.stat(component, dir_fd=fd, follow_symlinks=False)))
                child = os.open(component, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY, dir_fd=fd)
                os.close(fd)
                fd = child
            yield fd, path.split("/")[-1]
        finally:
            os.close(fd)

    def write(self, path, data):
        # All paths come from local templates, never archive extraction.
        with self.parent(path, create=True) as (folder, name):
            require(len(self.created) < MAX_FILES, "交付目录和文件总数超过 10 万项，请分开整理。")
            fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=folder)
            with os.fdopen(fd, "wb") as dest:
                self.created.append((path, os.fstat(fd)))
                dest.write(data)

    def rollback(self):
        for path, info in reversed(self.created):
            with suppress(OSError), self.parent(path) as (folder, name):
                if os.path.samestat(info, os.stat(name, dir_fd=folder, follow_symlinks=False)):
                    delete = os.rmdir if stat.S_ISDIR(info.st_mode) else os.unlink
                    delete(name, dir_fd=folder)


@contextmanager
def archive(stream, *, delivery=False):
    # CPython 3.11's ZIP/ZIP64 end record lets us cap the central directory
    # before ZipFile allocates a ZipInfo for every entry.
    end = zipfile._EndRecData(stream)
    limit = 256 * MIB if delivery else MAX_TOTAL
    require(os.fstat(stream.fileno()).st_size <= (128 * MIB if delivery else MAX_TOTAL)
            and end and not end[1] and not end[2] and end[3] == end[4]
            and end[4] <= MAX_FILES and end[5] <= 16 * MIB,
            "ZIP 过大、分卷或目录无效。请使用单个普通 ZIP。")
    with zipfile.ZipFile(stream) as z:
        files = {}
        seen = set()
        require(len(z.infolist()) == end[4], "ZIP 条目数量不一致。")
        for item in z.infolist():
            name = item.filename.removesuffix("/")
            safe_path(name)
            kind = stat.S_IFMT(item.external_attr >> 16)
            require(name not in seen and item.orig_filename == item.filename and
                    not item.flag_bits & 1 and not item.external_attr & 0x400 and
                    kind in (0, stat.S_IFDIR if item.is_dir() else stat.S_IFREG) and
                    item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
                    "ZIP 含重复项、链接、加密项或不支持的压缩方式。")
            seen.add(name)
            limit -= item.file_size
            require(limit >= 0, "ZIP 展开后超过容量限制，请分包。")
            if not item.is_dir():
                files[name] = item
            else:
                require(not item.file_size and not delivery)
        yield z, files


def payload(archive, entry):
    # Let ZipFile validate the local name and overlapping ranges. Decode the
    # body in bounded blocks and reject a stream longer than its declared size.
    with archive.open(entry):
        start = archive.fp.tell()
    archive.fp.seek(start)
    result = io.BytesIO()
    compressed = entry.compress_size
    decoder = zlib.decompressobj(-15) if entry.compress_type == zipfile.ZIP_DEFLATED else None
    while compressed:
        chunk = archive.fp.read(min(compressed, 65536))
        require(chunk)
        compressed -= len(chunk)
        while chunk:
            data = decoder.decompress(chunk, 65536) if decoder else chunk
            require(result.tell() + len(data) <= entry.file_size)
            result.write(data)
            chunk = decoder.unconsumed_tail if decoder else b""
            require(not decoder or not decoder.unused_data)
    if decoder and not decoder.eof:
        # A final DEFLATE match can straddle the output limit even with no
        # unconsumed input. Drain the remaining bytes with a bounded read.
        result.write(decoder.decompress(b"", 65536))
    data = result.getvalue()
    require((not decoder or decoder.eof) and len(data) == entry.file_size and zlib.crc32(data) == entry.CRC)
    return data


def count_pdf(data):
    if not data:
        return 0, "empty"
    try:
        reader = PdfReader(io.BytesIO(data), strict=True)
        if reader.is_encrypted:
            return None, "encrypted"
        pages = len(reader.pages)
    except Exception:
        return None, "unreadable"
    if not pages:
        return 0, "empty"
    return pages, "too_many_pages" if pages > MAX_PAGES else "ready"


def inventory(folder, filename, out):
    files = []
    if filename is None:
        skipped = walk(folder, files)
    else:
        require(filename.lower().endswith(".zip"), "清点输入须为资料目录或 ZIP。")
        skipped = 0
        with regular(folder, filename) as src, archive(src) as (z, members):
            for path, entry in sorted(members.items()):
                if not path.lower().endswith(".pdf") or "__MACOSX" in path.split("/"):
                    continue
                size = entry.file_size
                pages, status = (None, "too_large") if size > LIMIT else count_pdf(payload(z, entry))
                files.append(dict(path=path, pages=pages, bytes=size, status=status))
    require(len(files) <= MAX_FILES, "清单最多 10 万份 PDF，请分开清点。")
    for item in files:
        safe_path(item["path"])
    data = json.dumps(dict(schema=SCHEMA, files=files, skipped=skipped),
                      ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    require(len(data) <= 16 * MIB, "清单超过网页的 16 MiB 限制，请分开清点。")
    out.write(FILENAME, data)
    ready = [item for item in files if item["status"] == "ready"]
    return dict(files=len(files), ready=len(ready), pages=sum(item["pages"] for item in ready),
                issues=len(files)-len(ready), skipped=skipped, manifest=FILENAME)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs))
    return data


def page_count(value):
    require(type(value) is int and 1 <= value <= MAX_PAGES)
    return value


def plan(meta, prefix, counts):
    """Return an allowlist of generated relative names with expected digests."""
    require(type(meta) is dict)
    if meta.get("schema") == "handocs.batch/1":
        items = meta.get("items")
        require(type(items) is list and 1 <= len(items) <= 20)
        counts["batches"] += 1
        counts["documents"] += len(items)
        expected = {}
        links = ["## 批量文稿 · 第 {} 包".format(counts["batches"]), ""]
        for row in items:
            require(type(row) is dict and type(row.get("id")) is str and ORDER.fullmatch(row["id"]))
            name = row["id"] + ".md"
            pages = page_count(row.get("pages"))
            require(name not in expected)
            expected[name] = row
            links.append(f"- [{row['id']}]({prefix}/{name}) · {pages} 页")
        return expected, links

    require(meta.get("schema") == "handocs.knowledge/1")
    pages = page_count(meta.get("pages"))
    files, rows = meta.get("files"), meta.get("rows")
    expected = {"original/accepted.md", "chunks.jsonl", "notes/index.md"}
    expected.update(f"notes/p{n:04d}.md" for n in range(1, pages + 1))
    require(type(files) is dict and set(files) == expected and type(rows) is list and len(rows) == pages)
    parts = 0
    for n, row in enumerate(rows, 1):
        require(type(row) is dict and row.get("page") == n and
                type(row.get("parts")) is int and row["parts"] > 0)
        parts += row["parts"]
    require(meta.get("parts") == parts)
    counts["knowledge"] += 1
    return files, ["## 知识库 · 第 {} 包".format(counts["knowledge"]), "",
                   f"[逐页笔记]({prefix}/notes/index.md) · [验收稿]({prefix}/original/accepted.md)"
                   f" · [分段数据]({prefix}/chunks.jsonl)", "", f"{pages} 页 · {parts} 段"]


def unpack(src, prefix, out, counts, remaining):
    with archive(src, delivery=True) as (z, entries):
        require("manifest.json" in entries and entries["manifest.json"].file_size <= 2 * MIB)
        remaining -= sum(entry.file_size for entry in entries.values())
        require(remaining >= 0, "交付文件展开后合计超过 2 GiB，请分开整理。")
        raw = payload(z, entries["manifest.json"])
        meta = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        expected, lines = plan(meta, prefix, counts)
        require(set(entries) == set(expected) | {"manifest.json"})
        for name, check in expected.items():
            require(type(check) is dict and type(check.get("bytes")) is int and
                    0 < check["bytes"] == entries[name].file_size)
            data = payload(z, entries[name])
            require(len(data) == check["bytes"] and hashlib.sha256(data).hexdigest() == check.get("sha256"))
            out.write(f"{prefix}/{name}", data)
            del data
        out.write(f"{prefix}/manifest.json", raw)
        return remaining, lines


def review(raw):
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    require(next(rows, None) == ["订单号", "原页码", "处理方", "核对要求", "系统提示", "客户操作"])
    order, n = None, 0
    for n, row in enumerate(rows, 1):
        require(n <= MAX_PAGES and len(row) == 6 and (row[0] == "样例订单" or ORDER.fullmatch(row[0]))
                and (order is None or order == row[0]) and row[1] == str(n)
                and row[2] in ("平台本机", "外协") and row[3] in ("必核", "选核")
                and row[4] in ("有", "无") and row[5] in ("已修订", "已核对", "未标记"))
        order = row[0]
    require(n > 0)
    return n


def organize(folder, filename, out):
    names = [filename] if filename else sorted(
        name for name in os.listdir(folder) if name.lower().endswith(".zip")
        or re.fullmatch(r"(?:handocs-review-.+|review)\.csv", name, re.I))
    require(0 < len(names) <= 1000, "请提供 1 至 1,000 个交付 ZIP 或核对 CSV。")
    counts = dict(batches=0, documents=0, knowledge=0, reviews=0, index="index.md")
    lines = ["# HanDocs 交付索引", "", "ZIP 内容已与包内清单核对。独立 CSV 仅检查格式。", ""]
    remaining = MAX_TOTAL
    for idx, name in enumerate(names, 1):
        prefix = f"package-{idx:04d}"
        with regular(folder, name) as src:
            if name.lower().endswith(".zip"):
                remaining, group = unpack(src, prefix, out, counts, remaining)
            else:
                require(name.lower().endswith(".csv"), "整理输入须为交付 ZIP、核对 CSV 或其所在目录。")
                raw = src.read(MIB+1)
                require(len(raw) <= min(remaining, MIB))
                remaining -= len(raw)
                pages = review(raw)
                counts["reviews"] += 1
                out.write(f"{prefix}/review.csv", raw)
                group = [f"## 核对清单 · 第 {counts['reviews']} 份", "",
                         f"[打开清单]({prefix}/review.csv) · {pages} 页"]
            lines.extend([*group, ""])
    out.write("index.md", "\n".join(lines).encode("utf-8"))
    return counts


def run(command, source, destination):
    require(os.name == "posix", "当前版本支持 macOS 和 Linux。")
    path = Path(source).expanduser().absolute()
    is_dir = path.is_dir()
    require(".." not in Path(destination).parts, "请直接指定独立输出目录，不含上级跳转。")
    with directory(path if is_dir else path.parent) as folder:
        src = os.fstat(folder) if is_dir else os.stat(path.name, dir_fd=folder, follow_symlinks=False)
        require(is_dir or stat.S_ISREG(src.st_mode), "请使用普通文件或目录，不接受链接。")
        with directory(destination, source=src) as target:
            require(not os.listdir(target), "输出目录须为新目录或空目录，原文件未被覆盖。")
            out = Output(target)
            try:
                return command(folder, None if is_dir else path.name, out)
            except BaseException:
                out.rollback()
                raise


def main():
    parser = argparse.ArgumentParser(description="HanDocs 本地工具。只处理可信资料，不联网、不提交订单。")
    parser.add_argument("command", choices=["inventory", "organize"],
                        help="inventory 清点目录或 ZIP 内 PDF，organize 整理交付包与核对清单")
    parser.add_argument("input", help="可信本地输入，路径不含符号链接")
    parser.add_argument("output", help="资料目录外的独立新目录或空目录")
    parser.add_argument("--json", action="store_true", help="只输出单行 JSON 摘要")
    args = parser.parse_args()
    logging.getLogger("pypdf").setLevel(logging.CRITICAL + 1)
    command = inventory if args.command == "inventory" else organize
    try:
        result = run(command, args.input, args.output)
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, zlib.error,
            struct.error, OverflowError, csv.Error, EOFError) as exc:
        message = str(exc) if isinstance(exc, Rejected) else "请检查格式、压缩包、真实路径、权限和磁盘空间。"
        if args.json:
            print(json.dumps(dict(ok=False, error=message), ensure_ascii=False))
        else:
            print(message, file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(dict(ok=True, **result), ensure_ascii=False))
    elif command is inventory:
        print("共 {files} 份 PDF，可安排 {ready} 份、{pages} 页，需检查 {issues} 份，"
              "另跳过 {skipped} 项。\n已生成 {manifest}，含相对路径，请留在本机。".format(**result))
    else:
        print("已核对 {batches} 个文稿包（{documents} 份文稿）和 {knowledge} 个知识库包，"
              "另检查 {reviews} 份核对清单的格式。\n请打开 {index}。".format(**result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
