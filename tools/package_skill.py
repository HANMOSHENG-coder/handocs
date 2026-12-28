"""Build the unified HanDocs Skill from an explicit allowlist. No downloads or user data."""
import base64
import hashlib
from importlib.metadata import distribution
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
from io import BytesIO

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'handocs-skill.zip'


def bundle():
    dep = distribution('pypdf')
    if dep.version != '6.21.3':
        raise ValueError('需用 pypdf 6.21.3 构建离线包。')
    skill = ROOT / 'skills' / 'handocs'
    files = {key:(skill/key).read_bytes() for key in ['SKILL.md', 'agents/openai.yaml']}
    for name in ['handocs.py', 'inventory.py', 'skill_recommend.py', 'edge_customer.py', 'edge_link.py',
                 'skill_inputs.py', 'skill_delivery.py', 'knowledge_verify.py', 'knowledge_notes.py',
                 'knowledge_split.py']:
        files['scripts/'+name] = (ROOT/'tools'/name).read_bytes()
    # Only ship the installed distribution's own Python modules and license.
    for path in dep.files:
        if path.parts[0] == 'pypdf' and path.suffix == '.py' and '..' not in path.parts:
            key = 'scripts/' + str(path)
        elif path.parts[-2:] == ('licenses','LICENSE'):
            key = 'scripts/pypdf/LICENSE'
        else:
            continue
        raw = path.read_binary()
        digest = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).rstrip(b'=').decode()
        if not path.hash or path.hash.mode != 'sha256' or path.hash.value != digest:
            raise ValueError('pypdf 文件与安装清单不一致。')
        files[key] = raw
    if not {'scripts/pypdf/__init__.py','scripts/pypdf/LICENSE'} <= set(files):
        raise ValueError('pypdf 安装或许可不完整。')
    contents = BytesIO()
    with ZipFile(contents, 'w') as archive:
        for key, raw in sorted(files.items()):
            info = ZipInfo('handocs/'+key)
            info.external_attr = 0o100644 << 16
            archive.writestr(info,raw,compress_type=ZIP_DEFLATED,compresslevel=9)
    return contents.getvalue()


if __name__ == '__main__':
    OUT.write_bytes(bundle())
    print(OUT, OUT.stat().st_size)
