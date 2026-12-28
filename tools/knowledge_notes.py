"""Offline UTF-8 notes. Only fixed labels and validated integers form Markdown."""
from collections import Counter
import re


LIMIT = 249_999
GROUP = 50
MAX_FENCE = 16
STATUS = {'edited':'已修订','checked':'已核对','unmarked':'未标记'}
FLAGS = ('required','flagged','external')
FIELDS = {'page','parts','review',*FLAGS}
_ERROR = '知识库页码、文字或核对记录异常'
_SURROGATE = re.compile(r'[\ud800-\udfff]')
_CONTROLS = re.compile(r'[\x00-\x08\x0b-\x1f\x7f-\x9f\u061c\u200b\u200e\u200f'
                       r'\u2028-\u202e\u2060\u2066-\u206f\ufeff]')


def _require(condition):
    if not condition:
        raise ValueError(_ERROR)


def _number(page,total):
    _require(type(page) is int and type(total) is int and 1<=page<=total<=1000)


def _status(value):
    _require(type(value) is str and value in STATUS)
    return STATUS[value]


def _link(page,label):
    return f'[{label}](p{page:04d}.md)'


def _heading(a,b):
    return f'第{a}-{b}页' if a!=b else f'第{a}页'


def _literal(text):
    """Keep OCR inside a single inert block, including any Markdown tables.

    Some template extensions scan raw files before Markdown parsing. Represent
    their common opening sequences and directional controls visibly. Do not
    normalize other Unicode or remove indentation, tabs or blank lines.
    """
    _require(type(text) is str and len(text)<=LIMIT and not _SURROGATE.search(text))
    source = text.replace('\r\n','\n').replace('\r','\n')
    body = _CONTROLS.sub(lambda m:f'\\u{ord(m[0]):04X}',source)
    body = body.replace('<%',r'\u003C%').replace('{{',r'\u007B\u007B').replace('%%',r'\u0025\u0025')
    notes = []
    if not source.strip():
        notes.append('本页没有可见文字。')
    if source!=body:
        notes.append(r'模板标记或不可见控制字符已用 \uXXXX 形式标出。')
    # Bound the work and delimiter even for a 249,999-character run. Prefer
    # a delimiter absent anywhere, not just at the beginning of original lines.
    for size in range(3,MAX_FENCE+1):
        for ch in ('`','~'):
            fence = ch*size
            if fence not in body:
                return body,fence,notes
    # Both kinds have long runs. The visible prefix makes every body line
    # start with a non-whitespace, non-fence character, including empty lines.
    notes.append('本页含长串围栏字符，行首的「│ 」仅用于显示。')
    return '│ '+body.replace('\n','\n│ '),'```',notes


def render_page(page:int,total:int,text:str,review:str) -> bytes:
    _number(page,total)
    status = _status(review)
    body,fence,notes = _literal(text)
    nav = ['[返回索引](index.md)']
    if page>1:
        nav.append(_link(page-1,'上一页'))
    if page<total:
        nav.append(_link(page+1,'下一页'))
    header = [f'# 第 {page} 页',' · '.join(nav),f'共 {total} 页　·　客户核对状态 **{status}**',*notes]
    # Only generated text may occur on the opening or closing line.
    if not body.endswith('\n'):
        body += '\n'
    return ('\n\n'.join(header)+f'\n\n{fence}text\n{body}{fence}\n').encode('utf-8')


def render_index(total:int,rows:list[dict]) -> bytes:
    _number(1,total)
    _require(type(rows) is list and len(rows)==total)
    counts = Counter()
    for page,row in enumerate(rows,1):
        _require(type(row) is dict and row.keys()==FIELDS)
        _number(row['page'],total)
        _require(row['page']==page and type(row['parts']) is int and 1<=row['parts']<=LIMIT)
        _status(row['review'])
        _require(all(type(row[k]) is bool for k in FLAGS))
        counts[row['review']] += 1
        counts['parts'] += row['parts']
        for k in FLAGS:
            counts[k] += row[k]
    lines = [
        '# 页码索引','',
        f"**{total:,} 页 · {counts['parts']:,} 段**",'',
        '　·　'.join(f'{label} {counts[k]} 页' for k,label in STATUS.items()),'',
        f"必核 {counts['required']} 页　·　有提示 {counts['flagged']} 页　·　外协处理 {counts['external']} 页",'',
        '点击页码查看该页文字。处理方按最终交付版本标注，系统提示仅供核对。','',
    ]
    spans = [(start,min(start+GROUP-1,total)) for start in range(1,total+1,GROUP)]
    if len(spans)>1:
        lines.extend(['## 分组导航',''])
        for start in range(0,len(spans),5):
            lines.extend([' · '.join(f'[{_heading(a,b)}](#{_heading(a,b)})' for a,b in spans[start:start+5]),''])
    for a,b in spans:
        if len(spans)>1:
            lines.extend([f'## {_heading(a,b)}',''])
        lines.extend(['| 原页码 | 客户操作 | 核对要求 | 系统提示 | 处理方 | 段数 |',
                      '| --- | --- | --- | --- | --- | ---: |'])
        for row in rows[a-1:b]:
            page = row['page']
            fields = (_link(page,f'第 {page} 页'),STATUS[row['review']],
                      '必核' if row['required'] else '选核','有' if row['flagged'] else '无',
                      '外协' if row['external'] else '平台本机',str(row['parts']))
            lines.append('| '+' | '.join(fields)+' |')
        lines.append('')
        if len(spans)>1:
            lines.extend(['[返回分组导航](#分组导航)',''])
    return '\n'.join(lines).encode('utf-8')
