"""Lossless page-local chunks. All positions are Python str offsets, not bytes.

This is a conservative boundary detector, not a Markdown renderer. Treat every
returned value, including the optional heading, as untrusted plain data.
"""
from bisect import bisect_left, bisect_right
import re
import unicodedata


LIMIT = 1200
MAX_PARTS = 4096
_MIN_FILL = LIMIT//4
_EOL = '\r\n\v\f\x1c\x1d\x1e\x85\u2028\u2029'
_INVALID = re.compile('[\ud800-\udfff]')
_ATX = re.compile(r' {0,3}#{1,6}[ \t]+')
_FENCE = re.compile(r' {0,3}(`{3,}|~{3,})')
_ALIGN = re.compile(r':?-+:?')
_HTML = re.compile(r'<(table|pre|code|math|script|style)(?:[\s>])',re.I|re.ASCII)
_TEX = re.compile(r'\\begin\{((?:equation|align|aligned|alignat|flalign|split|array|matrix|'
                  r'[bBpVv]matrix|cases|gather|gathered|multline|displaymath|math|eqnarray|'
                  r'tabular|table)\*?)\}')
_INLINE = re.compile(r'\\[\\$()`\[\]]|`+|\$+')
_NL = r'(?:\r\n|\r(?!\n)|(?<!\r)\n|[\v\f\x1c-\x1e\x85\u2028\u2029])'
_BREAKS = (
    re.compile(_NL+r'(?:[ \t]*'+_NL+r')+'),
    re.compile(r'(?:[。！？；!?;…]+|\.(?![0-9]))[”’」』）】"\')\]]*[ \t]*'),
    re.compile(_NL),
    re.compile(r'[ \t]+'),
)


def _title(line):
    match = _ATX.match(line)
    if not match:
        return ''
    value = line[match.end():].strip()
    # Only a separate run of hashes closes a title. Preserve strings like C#.
    base = value.rstrip('#')
    if not base or base[-1] in ' \t':
        value = base.rstrip()
    if (not 1<=len(value)<=120 or any(ch in '<>[]`' or
            unicodedata.category(ch) in ('Cc','Cf') for ch in value)):
        return ''
    return value


def _table(first,second):
    if '|' not in first or '|' not in second:
        return False
    # Also keep consecutive framed rows when OCR omitted the delimiter row.
    if all(row.startswith('|') and row.endswith('|') and len(row)>1 for row in (first,second)):
        return True
    cells = second.removeprefix('|').removesuffix('|').split('|')
    return all(_ALIGN.fullmatch(cell.strip()) for cell in cells)


def _block_end(lines,i,line):
    """First line outside a protected block, or i for ordinary prose."""
    n = len(lines)
    fence = _FENCE.match(line)
    if fence:
        run = fence[1]
        if run[0]=='~' or '`' not in line[fence.end():]:
            for j in range(i+1,n):
                candidate = lines[j].rstrip(_EOL+' \t')
                tail = candidate.lstrip(' ')
                if len(candidate)-len(tail)<=3 and len(tail)>=len(run) and not tail.strip(run[0]):
                    return j+1
            return n
    body = line.strip()
    if not body:
        return i
    close = ''
    offset = 0
    if body.startswith(('$$',r'\[')):
        close = '$$' if body.startswith('$$') else r'\]'
        offset = 2
    elif body.startswith('<!--'):
        close,offset = '-->',4
    elif (tag := _HTML.match(body)):
        close,offset = '</'+tag[1].lower()+'>',tag.end()
    elif (formula := _TEX.match(body)):
        close,offset = r'\end{'+formula[1]+'}',formula.end()
    if close:
        if close in (body[offset:].lower() if close.startswith('</') else body[offset:]):
            # Let the inline scanner handle a formula followed by ordinary prose.
            if offset==2 and not body.endswith(close):
                return i
            return i+1
        for j in range(i+1,n):
            if close in (lines[j].lower() if close.startswith('</') else lines[j]):
                return j+1
        return n
    if '|' in body and i+1<n and _table(body,lines[i+1].strip()):
        j = i+2
        while j<n and '|' in lines[j] and not _FENCE.match(lines[j]):
            j += 1
        return j
    return i


def _inline(line,offset):
    """Protect balanced single-line code and math without rescanning unmatched runs."""
    close = ''
    for token in _INLINE.finditer(line):
        marker = token[0]
        if close:
            if marker==close:
                yield offset+start,offset+token.end()
                close = ''
        elif marker[0]=='`' or marker in ('$', '$$', r'\(', r'\['):
            start = token.start()
            close = {r'\(':r'\)',r'\[':r'\]'}.get(marker,marker)


def _structure(text):
    lines = text.splitlines(keepends=True)
    heads, labels, protected = [],[],[]
    i = offset = 0
    while i<len(lines):
        line = lines[i].rstrip(_EOL)
        end = _block_end(lines,i,line)
        if end!=i:
            start = offset
            while i<end:
                offset += len(lines[i])
                i += 1
            protected.append((start,offset))
            continue
        title = _title(line)
        if title:
            heads.append(offset)
            labels.append(title)
        if '$' in line or '`' in line or '\\' in line:
            protected.extend(_inline(line,offset))
        offset += len(lines[i])
        i += 1
    return heads,labels,protected


def _cut(text,start,heads,protected):
    limit = min(start+LIMIT,len(text))
    # Honor even short sections in ordinary documents. A pathological page
    # with thousands of headings must still have a bounded number of parts.
    at = bisect_left(heads,start+(_MIN_FILL if len(heads)>1024 else 1))
    if at<len(heads) and heads[at]<=limit:
        return heads[at]
    if limit==len(text):
        return limit
    if text[limit-1:limit+1]=='\r\n':
        limit -= 1
    left = start
    previous = bisect_left(protected,(limit,))-1
    if previous>=0:
        a,b = protected[previous]
        if b>limit:
            # Flush any prefix before an oversized block. A block alone may
            # exceed LIMIT. Never attach neighboring prose to that exception.
            return b if a==start else a
        left = max(left,b)
    for pattern in _BREAKS:
        pos = 0
        for match in pattern.finditer(text,left,limit):
            pos = match.end()
        if pos>=start+_MIN_FILL:
            return pos
    return limit


def split_page(page:int,text:str) -> list[dict]:
    """Split a single 1-based page. Joining part texts exactly restores the input."""
    if (type(page) is not int or not 1<=page<=1000 or type(text) is not str
            or len(text)>249999 or _INVALID.search(text)):
        raise ValueError('需要 1 至 1000 的整页页号及最多 249999 个字符的单页文字。')
    heads,labels,protected = _structure(text)
    chunks = []
    start = 0
    while start<len(text) or not chunks:
        end = _cut(text,start,heads,protected)
        part = len(chunks)+1
        # Except for up to 1,024 title starts and a final tail, short cuts
        # can only precede a block taking up the rest of a 1,200-char window.
        if part>MAX_PARTS or (text and end<=start):
            raise ValueError('单页分段异常。')
        h = bisect_right(heads,start)-1
        chunks.append(dict(id=f'p{page:04d}-c{part:04d}',page=page,part=part,start=start,
                           end=end,text=text[start:end],heading=labels[h] if h>=0 else '',
                           oversize=end-start>LIMIT))
        start = end
    return chunks
