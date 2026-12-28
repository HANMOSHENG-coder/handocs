"""Verify a complete HanDocs knowledge export without extraction or rendering HTML.

Run python3 -I -B knowledge_verify.py /path/to/package.zip with the two trusted
sibling helpers. A match proves internal consistency, not origin or OCR accuracy.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import zipfile
import zlib

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import knowledge_notes
import knowledge_split


MIB = 1024 * 1024
MAX_ARCHIVE = 128 * MIB
MAX_EXPANDED = 256 * MIB
MAX_LINE = 2 * MIB
MAX_PAGES = 1000
MAX_TEXT = 249999
ERROR = '知识库包无法核验，请检查原始文件、版本和大小。'
END = struct.Struct('<4s4H2IH')
LOCAL = struct.Struct('<4s5H3I2H')
ORIGINAL = 'original/accepted.md'
PARTS = 'chunks.jsonl'
INDEX = 'notes/index.md'
DIGEST = re.compile(r'[0-9a-f]{64}')


def _require(condition):
    if not condition:
        raise ValueError(ERROR)


def _reject(_):
    raise ValueError(ERROR)


def _unique(pairs):
    result = dict(pairs)
    _require(len(pairs) == len(result))
    return result


def _json(raw, keys):
    obj = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique,
                     parse_constant=_reject, parse_float=_reject)
    _require(type(obj) is dict and obj.keys() == set(keys))
    return obj


def _read(path):
    path = Path(path)
    _require(not path.is_symlink() and path.is_file())
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_BINARY', 0)
    with os.fdopen(os.open(path, flags), 'rb') as stream:
        meta = os.fstat(stream.fileno())
        _require(stat.S_ISREG(meta.st_mode) and END.size <= meta.st_size <= MAX_ARCHIVE)
        data = stream.read(meta.st_size + 1)
        _require(len(data) == meta.st_size)
        return data


def _directory(data):
    # Bound directory allocation *before* handing an untrusted archive to zipfile.
    sig, disk, first, here, count, size, offset, comment = END.unpack_from(data, len(data)-END.size)
    _require(sig == b'PK\x05\x06' and disk == first == comment == 0 and here == count)
    _require(5 <= count <= MAX_PAGES+4 and 46*count <= size <= 80*count)
    _require(offset + size + END.size == len(data))
    # A ZIP64 locator would override these bounds in the standard ZIP reader.
    _require(data[-END.size-20:-END.size-16] != b'PK\x06\x07')
    return count, offset


def _members(archive, data, count, offset):
    items = archive.infolist()
    _require(len(items) == count and archive.start_dir == offset)
    _require(sum(item.file_size for item in items) <= MAX_EXPANDED)
    _require(sum(46+len(item.orig_filename) for item in items) == len(data)-offset-END.size)
    position = 0
    members = {}
    for item in sorted(items, key=lambda x: x.header_offset):
        name = item.filename
        _require(name == item.orig_filename and name.isascii() and name not in members)
        _require(not item.is_dir() and not item.extra and not item.comment and not item.volume)
        _require(stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG)
                 and not (item.external_attr & 0x418))  # DOS directory, label or reparse point
        _require(item.flag_bits in (0,0x800) and item.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED))
        _require(item.header_offset == position and item.file_size > 0 and item.compress_size > 0)
        sig, _, flags, method, _, _, crc, compressed, size, length, extra = LOCAL.unpack_from(data,position)
        _require(sig == b'PK\x03\x04' and flags == item.flag_bits and method == item.compress_type and extra == 0)
        _require((crc,compressed,size) == (item.CRC,item.compress_size,item.file_size))
        start = position + LOCAL.size + length
        _require(data[position+LOCAL.size:start] == name.encode('ascii'))
        position = start + compressed
        _require(position <= offset)
        members[name] = (item,start)
    _require(position == offset)
    return members


def _payload(data, member):
    # ZipExtFile caps output at the *declared* size. Check the raw compressed
    # stream as well, refusing a forged short length, trailing data or bad end.
    item, start = member
    remaining = item.file_size
    crc = 0
    digest = hashlib.sha256()
    decoder = zlib.decompressobj(-15) if item.compress_type == zipfile.ZIP_DEFLATED else None
    end = start + item.compress_size
    block = 65536
    for pos in range(start,end,block):
        raw = data[pos:min(pos+block,end)]
        while raw:
            if decoder is not None:
                part = decoder.decompress(raw, min(remaining+1,block))
                _require(not decoder.unused_data)
                raw = decoder.unconsumed_tail
            else:
                part, raw = raw, b''
            remaining -= len(part)
            _require(remaining >= 0)
            crc = zlib.crc32(part,crc)
            digest.update(part)
    _require((decoder is None or decoder.eof) and remaining == 0 and crc == item.CRC)
    return digest.hexdigest()


def _manifest(archive, data, members):
    item = members['manifest.json']
    _require(item[0].file_size <= MAX_LINE)
    _payload(data,item)
    doc = _json(archive.read('manifest.json'), ('schema','pages','parts','oversize','rows','files'))
    _require(doc['schema'] == 'handocs.knowledge/1')
    pages, rows, files = doc['pages'], doc['rows'], doc['files']
    _require(all(type(doc[k]) is int for k in ('pages','parts','oversize')))
    _require(1 <= pages <= MAX_PAGES and type(rows) is list and len(rows) == pages)
    _require(0 <= doc['oversize'] <= doc['parts'])
    for i, row in enumerate(rows,1):
        _require(type(row) is dict and row.keys() == {'page','parts','review','required','flagged','external'})
        _require(type(row['page']) is int and row['page'] == i)
        _require(type(row['parts']) is int and 1 <= row['parts'] <= knowledge_split.MAX_PARTS)
        _require(all(type(row[k]) is bool for k in ('required','flagged','external')))
        _require(row['review'] in ('checked','edited','unmarked') and
                 not (row['required'] and row['review'] == 'unmarked'))
    _require(doc['parts'] == sum(row['parts'] for row in rows))
    wanted = {ORIGINAL, PARTS, INDEX} | {f'notes/p{i:04d}.md' for i in range(1,pages+1)}
    _require(type(files) is dict and files.keys() == wanted and members.keys() == wanted | {'manifest.json'})
    for name, info in files.items():
        _require(type(info) is dict and info.keys() == {'bytes','sha256'})
        _require(type(info['bytes']) is int and info['bytes'] == members[name][0].file_size)
        _require(type(info['sha256']) is str and DIGEST.fullmatch(info['sha256']))
        _require(info['sha256'] == _payload(data,members[name]))
    return doc


def _page(stream, page, count):
    actual = []
    cursor = 0
    for number in range(1,count+1):
        raw = stream.readline(MAX_LINE+1)
        _require(len(raw) <= MAX_LINE and raw.endswith(b'\n') and b'\r' not in raw)
        part = _json(raw, ('id','page','part','start','end','text','heading','oversize'))
        _require(all(type(part[k]) is int for k in ('page','part','start','end')))
        _require(type(part['text']) is str and type(part['heading']) is str and len(part['heading']) <= 120)
        _require(part['id'] == f'p{page:04d}-c{number:04d}' and (part['page'],part['part']) == (page,number))
        _require(part['start'] == cursor and (part['text'] or count == 1) and '\0' not in part['text'])
        cursor += len(part['text'])
        _require(part['end'] == cursor <= MAX_TEXT and part['oversize'] is (len(part['text']) > 1200))
        actual.append(part)
    text = ''.join(p['text'] for p in actual)
    _require(actual == knowledge_split.split_page(page,text))
    return text, sum(p['oversize'] for p in actual)


def _note(archive, name, expected):
    _require(archive.getinfo(name).file_size == len(expected) and archive.read(name) == expected)


def _verify(data):
    count, offset = _directory(data)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        doc = _manifest(archive,data,_members(archive,data,count,offset))
        pages, rows = doc['pages'], doc['rows']
        oversize = 0
        totals = dict(checked=0, edited=0, unmarked=0)
        _note(archive,INDEX,knowledge_notes.render_index(pages,rows))
        with archive.open(PARTS) as stream, archive.open(ORIGINAL) as delivery:
            for row in rows:
                page, review = row['page'], row['review']
                text, long_parts = _page(stream,page,row['parts'])
                oversize += long_parts
                totals[review] += 1
                # Literal page headings may occur in a customer's own text.
                # Recreate the delivery, never split it on those headings.
                content = (('' if page == 1 else '\n\n') + f'## 第 {page} 页\n\n' + text).encode('utf-8')
                _require(delivery.read(len(content)) == content)
                _note(archive,f'notes/p{page:04d}.md',knowledge_notes.render_page(page,pages,text,review))
            _require(stream.read(1) == b'' and delivery.read(2) == b'\n')
        _require(oversize == doc['oversize'])
    return dict(pages=pages, parts=doc['parts'], oversize=oversize, **totals,
                sha256=hashlib.sha256(data).hexdigest())


def verify(path: Path) -> dict:
    """Verify a local ZIP. Never expose archive names, document text or paths in errors."""
    try:
        return _verify(_read(path))
    except Exception:
        raise ValueError(ERROR) from None


def main(argv):
    if len(argv) != 1:
        print('请运行 python3 -I -B knowledge_verify.py 文件.zip',file=sys.stderr)
        return 2
    try:
        print(json.dumps(verify(Path(argv[0])),sort_keys=True))
        return 0
    except ValueError:
        print(ERROR,file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
