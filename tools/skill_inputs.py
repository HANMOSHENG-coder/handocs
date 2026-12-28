"""Local-only PDF inventory and digest-bound snapshots for the HanDocs Skill."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import re
import stat
import struct
import sys
import tempfile
import unicodedata
import zipfile
import zlib

from pypdf import PdfReader


# Keep these aligned with long_render and the public inventory tool. The Skill
# does not import the server, its PDF renderer, or its credentials.
MAX_BYTES = 512 * 1024**2
MAX_PAGES = 1000
MAX_ZIP = 2 * 1024**3
MAX_ITEMS = 100_000
BLOCK = 64 * 1024
CHANGED = "文件或清单已变化，请重新清点并确认。"
UNSAFE = "路径含链接、特殊文件或不安全的文件名。"
BAD_ZIP = "ZIP 已损坏、分卷、加密或含不支持的条目。"
ZIP_ERRORS = (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, struct.error,
              zlib.error, NotImplementedError, UnicodeError)


class _Issue(ValueError):
    """Safe diagnostic without parser output, contents or absolute paths."""


def _check(condition, reason):
    if not condition:
        raise _Issue(reason)


def _safe(name):
    _check(isinstance(name, str) and name.isprintable() and len(name) <= 4096
           and "\\" not in name and ":" not in name
           and all(part not in ("", ".", "..") for part in name.split("/")), UNSAFE)


def _key(name):
    return unicodedata.normalize("NFC", name).casefold()


def _stamp(fd):
    info = os.fstat(fd)
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


@contextmanager
def _directory(parts, parent=None):
    """Pin each path component, including the ancestors of the chosen root."""
    flags = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open("/", flags) if parent is None else os.dup(parent)
    try:
        for part in parts:
            _check(part not in ("", ".", ".."), UNSAFE)
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _regular(root, name):
    *parts, leaf = name.split("/")
    with _directory(parts, root) as fd:
        before = os.stat(leaf, dir_fd=fd, follow_symlinks=False)
        _check(stat.S_ISREG(before.st_mode), UNSAFE)
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(leaf, flags, dir_fd=fd), "rb") as stream:
            _check(os.path.samestat(before, os.fstat(stream.fileno())), CHANGED)
            stamp = _stamp(stream.fileno())
            yield stream
            _check(stamp == _stamp(stream.fileno()), CHANGED)


def _walk(root, prefix="", depth=0):
    """Enumerate ordinary entries without following links, even to directories."""
    for leaf in sorted(os.listdir(root)):
        name = prefix + leaf
        try:
            _safe(name)
            mode = os.stat(leaf, dir_fd=root, follow_symlinks=False).st_mode
            if stat.S_ISDIR(mode):
                _check(depth < 128, "目录层级过深，请分批处理。")
                with _directory([leaf], root) as child:
                    yield from _walk(child, name + "/", depth + 1)
            elif stat.S_ISREG(mode):
                yield name, ""
            else:
                yield name, UNSAFE
        except _Issue as exc:
            yield name.encode("utf-8", "backslashreplace").decode(), str(exc)
        except OSError:
            yield name, "目录或文件无法读取。"


@contextmanager
def _archive(stream):
    # Bound central directory allocation *before* ZipFile builds its index.
    end = zipfile._EndRecData(stream)
    _check(os.fstat(stream.fileno()).st_size <= MAX_ZIP and end and not end[1]
           and not end[2] and end[3] == end[4] and end[4] <= MAX_ITEMS
           and end[5] <= 16 * 1024**2, "ZIP 目录无效或超限，请分包处理。")
    with zipfile.ZipFile(stream) as archive:
        _check(len(archive.infolist()) == end[4], BAD_ZIP)
        members, seen, total = {}, set(), 0
        for item in archive.infolist():
            name = item.filename.removesuffix("/")
            _safe(name)
            key = _key(name)
            _check(key not in seen, "ZIP 存在同名或大小写冲突的路径，请重命名。")
            seen.add(key)
            kind = stat.S_IFMT(item.external_attr >> 16)
            _check(item.orig_filename == item.filename and not item.flag_bits & 1
                   and not item.external_attr & 0x400
                   and kind in (0, stat.S_IFDIR if item.is_dir() else stat.S_IFREG)
                   and item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                   and (not item.is_dir() or not item.file_size), BAD_ZIP)
            total += item.file_size
            _check(total <= MAX_ZIP, "ZIP 展开超过 2 GiB，请分包处理。")
            if not item.is_dir():
                members[name] = item
        leaves = {_key(name) for name in members}
        for name in seen:
            _check(not any(name[:i] in leaves for i, ch in enumerate(name) if ch == "/"),
                   "ZIP 文件与文件夹路径冲突。")
        yield archive, members


def _inflate(archive, item):
    """Validate local header and verify the exact expansion, not a truncated prefix."""
    with archive.open(item):
        start = archive.fp.tell()
    archive.fp.seek(start)
    remaining = item.compress_size
    decoder = zlib.decompressobj(-15) if item.compress_type == zipfile.ZIP_DEFLATED else None
    crc = 0
    while remaining:
        data = archive.fp.read(min(remaining, BLOCK))
        _check(data, BAD_ZIP)
        remaining -= len(data)
        while data:
            block = decoder.decompress(data, BLOCK) if decoder else data
            _check(not decoder or not decoder.unused_data, BAD_ZIP)
            data = decoder.unconsumed_tail if decoder else b""
            crc = zlib.crc32(block, crc)
            yield block
    if decoder and not decoder.eof:
        tail = decoder.decompress(b"", BLOCK)
        crc = zlib.crc32(tail, crc)
        yield tail
    _check((not decoder or decoder.eof) and crc == item.CRC, BAD_ZIP)


def _read_pdf(target, size, chunks):
    _check(5 <= size <= MAX_BYTES, "文件为空、过短或超过 512 MiB。")
    checksum = hashlib.sha256()
    for block in chunks:
        _check(target.tell() + len(block) <= size, CHANGED)
        checksum.update(block)
        target.write(block)
    _check(target.tell() == size, CHANGED)
    target.seek(0)
    _check(target.read(5) == b"%PDF-", "无有效 PDF 文件头。")
    target.seek(0)
    try:
        with PdfReader(target, strict=True) as reader:
            _check(not reader.is_encrypted, "PDF 已加密。")
            pages = len(reader.pages)
    except _Issue:
        raise
    except Exception:
        raise _Issue("PDF 无法读取，请检查文件是否损坏或加密。") from None
    _check(1 <= pages <= MAX_PAGES, "PDF 无页面或超过 1000 页。")
    target.seek(0)
    return dict(size=size, pages=pages, sha256=checksum.hexdigest())


@contextmanager
def _source(source):
    """Yield a lazy listing and a loader. No ZIP member is extracted by name."""
    try:
        _check(os.name == "posix", "此版本需要 macOS 或 Linux。")
        path = Path(source).expanduser().absolute()
        parts = path.parts[1:]
        # macOS TemporaryDirectory commonly uses the system /var and /tmp aliases.
        if sys.platform == "darwin" and parts and parts[0] in ("var", "tmp"):
            parts = ("private", *parts)
        _check(parts and ".." not in parts, UNSAFE)
        with _directory(parts[:-1]) as parent:
            name = parts[-1]
            mode = os.stat(name, dir_fd=parent, follow_symlinks=False).st_mode
            if stat.S_ISREG(mode) and name.lower().endswith(".zip"):
                with _regular(parent, name) as stream, _archive(stream) as (archive, items):
                    def load_zip(path, out):
                        _check(path in items, CHANGED)
                        item = items[path]
                        return _read_pdf(out, item.file_size, _inflate(archive, item))
                    yield ((p, "") for p in sorted(items)), load_zip
                return
            directory = stat.S_ISDIR(mode)
            _check(directory or stat.S_ISREG(mode) and name.lower().endswith(".pdf"),
                   "请选择普通 PDF、资料目录或 ZIP 文件，不能使用链接。")
            if not directory:
                _safe(name)
            with _directory([name] if directory else [], parent) as root:
                def load_path(path, out):
                    _check(directory or name == path, CHANGED)
                    with _regular(root, path) as stream:
                        return _read_pdf(out, os.fstat(stream.fileno()).st_size,
                                         iter(lambda: stream.read(BLOCK), b""))
                yield _walk(root) if directory else [(name, "")], load_path
    except _Issue:
        raise
    except ZIP_ERRORS:
        raise ValueError(BAD_ZIP) from None
    except (ValueError, TypeError, OSError, RuntimeError, OverflowError):
        raise ValueError("输入不可用，请检查权限、链接、原件变化或临时空间。") from None


def scan(source: Path) -> dict:
    """Inventory trusted local PDFs without uploading or retaining their contents."""
    files, issues = [], []
    with _source(source) as (listing, load):
        names = {}
        for name, reason in listing:
            if reason or not name.lower().endswith(".pdf"):
                issues.append(dict(path=name, reason=reason or "非 PDF 文件，已跳过。"))
            else:
                names.setdefault(_key(name), []).append(name)
        for group in names.values():
            if len(group) > 1:
                issues.extend(dict(path=n, reason="同名路径冲突，请重命名。") for n in group)
                continue
            name = group[0]
            try:
                with tempfile.SpooledTemporaryFile(max_size=8 * 1024**2) as tmp:
                    files.append(dict(path=name, **load(name, tmp)))
            except _Issue as exc:
                issues.append(dict(path=name, reason=str(exc)))
            except OSError:
                issues.append(dict(path=name, reason="无法读取文件或写入临时空间。"))
    return dict(files=files, issues=issues)


@contextmanager
def open_pdf(source: Path, entry: dict):
    """Yield the verified bytes at offset zero. A later input edit cannot change them."""
    _check(isinstance(entry, dict), CHANGED)
    name = entry.get("path")
    _safe(name)
    _check(name.lower().endswith(".pdf") and type(entry.get("size")) is int
           and type(entry.get("pages")) is int and isinstance(entry.get("sha256"), str)
           and re.fullmatch("[0-9a-f]{64}", entry["sha256"]), CHANGED)
    with tempfile.SpooledTemporaryFile(max_size=8 * 1024**2) as tmp:
        with _source(source) as (_, load):
            observed = load(name, tmp)
            _check(all(entry[k] == v for k, v in observed.items()), CHANGED)
        yield tmp
