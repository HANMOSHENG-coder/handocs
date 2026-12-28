"""Assemble a verified, local HanDocs batch. Never interpret input names as output paths."""
from contextlib import contextmanager, suppress
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import zipfile

import knowledge_verify as verifier


_INVALID = '交付文件、页数或清单核验失败。请检查已下载结果和目录权限。'
_EXISTS = '交付目录已存在，请使用新目录。'
_DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
_UNSAFE = re.compile(r'[\\\x00-\x1f\x7f-\x9f\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069\ud800-\udfff]')


def _require(ok):
    if not ok:
        raise ValueError(_INVALID)


def _relative(name):
    _require(isinstance(name, str) and 0 < len(name) <= 4096 and
             not _UNSAFE.search(name) and not re.match(r'[a-zA-Z]:', name) and
             all(part not in ('', '.', '..') for part in name.split('/')))
    return name


def _literal(value):
    # Keep labels inert even with Obsidian template extensions or Markdown punctuation.
    body = value.replace(chr(96), r'\u0060').replace('<', r'\u003C')
    body = body.replace('{{', r'\u007B\u007B').replace('%%', r'\u0025\u0025')
    return chr(96) + body + chr(96)


@contextmanager
def _directory(path):
    path = Path(path).absolute()
    _require('..' not in path.parts)
    # System temp paths on macOS may start with a standard /var or /tmp alias.
    if sys.platform == 'darwin' and path.parts[1:2] in (('var',), ('tmp',)):
        path = Path('/private').joinpath(*path.parts[1:])
    fd = os.open(path.anchor, _DIRECTORY)
    try:
        for part in path.parts[1:]:
            child = os.open(part, _DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _source(path, limit):
    path = Path(path)
    with _directory(path.parent) as folder:
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
        with os.fdopen(fd, 'rb') as source:
            meta = os.fstat(fd)
            _require(stat.S_ISREG(meta.st_mode) and 0 < meta.st_size <= limit)
            yield source
            end = os.fstat(fd)
            _require((meta.st_size, meta.st_mtime_ns) == (end.st_size, end.st_mtime_ns))


class _Output:
    """Use a pinned root, exclusive writes and inode-aware cleanup after a failed build."""
    def __init__(self, root):
        self.root = root
        self.created = []

    @contextmanager
    def _parent(self, path, create=False):
        fd = os.dup(self.root)
        prefix = ''
        try:
            for part in path.split('/')[:-1]:
                prefix += part + '/'
                if create:
                    try:
                        os.mkdir(part, 0o700, dir_fd=fd)
                    except FileExistsError:
                        pass
                    else:
                        self.created.append((prefix[:-1], os.stat(part, dir_fd=fd, follow_symlinks=False)))
                child = os.open(part, _DIRECTORY, dir_fd=fd)
                os.close(fd)
                fd = child
            yield fd, path.split('/')[-1]
        finally:
            os.close(fd)

    def create(self, path):
        with self._parent(path, True) as (folder, name):
            fd = os.open(name, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=folder)
            self.created.append((path, os.fstat(fd)))
            return os.fdopen(fd, 'w+b')

    def rollback(self):
        for path, info in reversed(self.created):
            with suppress(OSError), self._parent(path) as (folder, name):
                if os.path.samestat(info, os.stat(name, dir_fd=folder, follow_symlinks=False)):
                    remove = os.rmdir if stat.S_ISDIR(info.st_mode) else os.unlink
                    remove(name, dir_fd=folder)


@contextmanager
def _new_folder(target):
    with _directory(target.parent) as parent:
        os.mkdir(target.name, 0o700, dir_fd=parent)
        fd = os.open(target.name, _DIRECTORY, dir_fd=parent)
        root = os.fstat(fd)
        output = _Output(fd)
        try:
            yield output
            _require(os.path.samestat(root, os.stat(target.name, dir_fd=parent, follow_symlinks=False)))
        except BaseException:
            output.rollback()
            with suppress(OSError):
                if os.path.samestat(root, os.stat(target.name, dir_fd=parent, follow_symlinks=False)):
                    os.rmdir(target.name, dir_fd=parent)
            raise
        finally:
            os.close(fd)


def _verified(row):
    with _source(row['knowledge'], verifier.MAX_ARCHIVE) as source:
        raw = source.read(verifier.MAX_ARCHIVE + 1)
    _require(len(raw) <= verifier.MAX_ARCHIVE)
    # Verify and unpack the very same immutable bytes, even if the source is replaced.
    proof = verifier._verify(raw)
    _require(proof['pages'] == row['pages'])
    digest = hashlib.sha256()
    with zipfile.ZipFile(io.BytesIO(raw)) as package, package.open(verifier.ORIGINAL) as original:
        with _source(row['md'], verifier.MAX_EXPANDED) as md:
            while block := original.read(65536):
                _require(md.read(len(block)) == block)
                digest.update(block)
            _require(not md.read(1) and digest.hexdigest() == row['result_sha256'])
    return raw, proof


def _put(output, bundle, name, source):
    item = zipfile.ZipInfo(name)
    item.compress_type = zipfile.ZIP_DEFLATED
    item.external_attr = (stat.S_IFREG | 0o600) << 16
    with output.create(name) as file, bundle.open(item, 'w') as member:
        while block := source.read(65536):
            file.write(block)
            member.write(block)


def _assemble(output, bundle, rows, issues, engine, batch):
    _require(rows and isinstance(engine, str) and engine and isinstance(batch, str) and batch)
    docs, orders, names, entries, problems = {}, {}, set(), [], []
    notes = []
    parts = 0
    for row in rows:
        name = _relative(row['path'])
        sha, oid = row['sha256'], row['oid']
        _require(name.lower().endswith('.pdf') and name not in names and
                 verifier.DIGEST.fullmatch(sha) and verifier.DIGEST.fullmatch(row['result_sha256'])
                 and re.fullmatch('[A-F0-9]{16}', oid)
                 and type(row['pages']) is int and 1 <= row['pages'] <= verifier.MAX_PAGES
                 and type(row['mills']) is int and row['mills'] >= 0)
        names.add(name)
        _require(orders.setdefault(oid, sha) == sha)
        duplicate = sha in docs
        if not duplicate:
            raw, proof = _verified(row)
            prefix = f'documents/{len(docs)+1:04d}/'
            docs[sha] = (row, prefix, proof)
            parts += proof['parts']
            members = ['manifest.json', verifier.ORIGINAL, verifier.PARTS, verifier.INDEX]
            members.extend(f'notes/p{page:04d}.md' for page in range(1, row['pages'] + 1))
            with zipfile.ZipFile(io.BytesIO(raw)) as package:
                for member in members:
                    with package.open(member) as stream:
                        _put(output, bundle, prefix + member, stream)
            del raw
        else:
            first, prefix, proof = docs[sha]
            _require(row['mills'] == 0 and all(first[k] == row[k] for k in ('oid', 'pages', 'result_sha256')))
            if (row['md'], row['knowledge']) != (first['md'], first['knowledge']):
                _require(_verified(row)[1] == proof)
        entry = {key: row[key] for key in ('path', 'sha256', 'oid', 'pages', 'mills', 'result_sha256')}
        entry.update(index=prefix + verifier.INDEX, markdown=prefix + verifier.ORIGINAL,
                     chunks=prefix + verifier.PARTS, knowledge_sha256=proof['sha256'], duplicate=duplicate)
        entries.append(entry)
        tag = ' · 复用结果' if duplicate else ''
        notes.append(f"- {_literal(name)} · {row['pages']} 页{tag} · [逐页笔记]({entry['index']}) · [原始文稿]({entry['markdown']})")
    for number, issue in enumerate(issues, 1):
        reason = issue['reason']
        _require(isinstance(reason, str) and reason and not _UNSAFE.search(reason))
        # A rejected filename must not prevent delivery of the healthy documents.
        try:
            label = _relative(issue['path'])
        except ValueError:
            label = f'异常路径 {number}'
        problems.append(dict(path=label, reason=reason))
    stats = dict(files=len(entries), documents=len(docs), duplicates=len(entries)-len(docs),
                 pages=sum(v[0]['pages'] for v in docs.values()), source_pages=sum(v['pages'] for v in entries),
                 parts=parts, mills=sum(v['mills'] for v in entries), issues=len(problems))
    meta = dict(schema='handocs.skill-delivery/1', batch=batch, engine=engine, summary=stats,
                items=entries, issues=problems)
    manifest = json.dumps(meta, ensure_ascii=False, indent=2).encode() + b'\n'
    _put(output, bundle, 'manifest.json', io.BytesIO(manifest))
    lines = ['# HanDocs 文档索引', '',
             f"已交付 {stats['files']} 份，实际解析 {stats['documents']} 份，共 {stats['pages']} 页。"
             f"另有 {len(problems)} 项需检查。", '',
             '逐页笔记保留页码与核对状态。原始文稿含文档原文，建议用纯文本查看。', '',
             '## 已交付', '', *notes]
    if problems:
        lines.extend(['', '## 需检查', ''])
        lines.extend(f"- {_literal(v['path'])} · {_literal(v['reason'])}" for v in problems)
    index = ('\n'.join(lines) + '\n').encode()
    item = zipfile.ZipInfo('index.md')
    item.external_attr = (stat.S_IFREG | 0o600) << 16
    bundle.writestr(item, index, compress_type=zipfile.ZIP_DEFLATED)
    return stats, index


def build(target: Path, rows: list[dict], issues: list[dict], *, engine: str, batch: str) -> dict:
    """Write a new standalone vault and a ZIP containing the same files, without client secrets."""
    try:
        target = Path(target).absolute()
        _require(target.name not in ('', '.', '..'))
        with _new_folder(target) as output:
            with output.create('HanDocs.zip') as archive:
                with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as bundle:
                    stats, index = _assemble(output, bundle, rows, issues, engine, batch)
                archive.seek(0)
                digest = hashlib.file_digest(archive, 'sha256').hexdigest()
            with output.create('index.md') as dest:
                dest.write(index)
        return dict(stats, archive_sha256=digest, archive=str(target/'HanDocs.zip'),
                    index=str(target/'index.md'), manifest=str(target/'manifest.json'))
    except FileExistsError:
        raise ValueError(_EXISTS) from None
    except Exception:
        raise ValueError(_INVALID) from None
