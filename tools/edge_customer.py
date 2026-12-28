"""Customer for one invited, public-PDF session. Requires no local MinerU installation."""
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import time
from zipfile import ZipFile

from edge_link import Error, Link
import knowledge_verify
import skill_delivery
from skill_inputs import open_pdf, scan
from skill_recommend import recommendation

BLOCK = 4 * 1024**2
ACCESS = ('仅限有权公开的测试 PDF。原文件会传到运营方 Mac，接单设备可看到每页图像及文字。'
          '按页数、来源、报价与文件完整性自动验收，未逐字校对，不发生真实扣款。')


def check(condition, message='订单、授权或交付核验不通过，已暂停'):
    if not condition:
        raise Error(409, message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def confirmation(plan):
    stable = dict(plan, offer={k: v for k, v in plan['offer'].items() if k != 'ready'})
    return digest(json.dumps(stable, ensure_ascii=False, sort_keys=True).encode())[:24]


def prepare(link, source, output):
    check(source.exists(), '输入路径不存在，请核对本机文件或目录路径')
    try:
        inventory = scan(source)
    except ValueError as exc:
        raise Error(400, str(exc)) from None
    unique = {}
    for entry in inventory['files']:
        unique.setdefault(entry['sha256'], entry)
    if not unique:
        reason = next((item['reason'] for item in inventory['issues']), '目录或压缩包为空')
        raise Error(400, '未找到可处理的 PDF。'+reason)
    # No filename, digest or content leaves this machine during planning.
    link.bind()
    info = link.call('info')
    check(info['session'] == link.session and info['terms'] == 'pilot-v2' and
          type(info['unit']) is int and 0 < info['unit'] <= 1000 and
          re.fullmatch(r'\d+\.\d+\.\d+', info['version']), '邀请、计价或条款异常')
    pages = sum(f['pages'] for f in unique.values())
    size = sum(f['size'] for f in unique.values())
    limits = info['limits']
    allowed = pages <= limits['pages'] and len(unique) <= limits['documents'] and size <= limits['bytes']
    ready = info['ready'] is True and allowed
    if ready:
        check(re.fullmatch('[0-9A-F]{12}', info['recipient']))
    plan = dict(source=str(source), output=str(output), origin=link.origin, expires=link.expires,
                access=ACCESS, offer=info, inventory=inventory, documents=len(unique), pages=pages,
                bytes=size, mills=pages*info['unit'])
    return plan, unique, ready, allowed


def submit(link, source, file, info):
    if not info['ready']:
        # A worker may go away after returning the last page. Only a previously
        # submitted order is recoverable. Never start an upload while offline.
        saved = link.call('recover', dict(sha256=file['sha256']))
        check(saved.get('oid'), '接单设备离线，该文件尚未下单，请等待设备上线')
        return saved['id'], saved['oid']
    with open_pdf(source, file) as pdf:
        hashes = [digest(block) for block in iter(lambda: pdf.read(BLOCK), b'')]
        request = {k: info[k] for k in ('unit', 'terms', 'recipient', 'version', 'rate')}
        start = link.call('start', dict(request, hashes=hashes, public=True, pages=file['pages'],
                                       size=file['size'], sha256=file['sha256']))
        key = start['id']
        check(re.fullmatch(r'[a-f0-9]{32}', key))
        if start.get('oid'):
            return key, start['oid']
        check(0 <= start['next'] <= len(hashes))
        pdf.seek(start['next'] * BLOCK)
        for index in range(start['next'], len(hashes)):
            ack = link.call(f'part/{key}/{index}', pdf.read(BLOCK))
            check(ack == dict(id=key, next=index+1))
    offer = link.call('quote/'+key)
    check(offer['recipients'] == [info['recipient']] and offer['version'] == info['rate'] and
          offer['terms'] == info['terms'] and offer['scope'] == 'shared' and
          offer['pages'] == file['pages'] and offer['total'] == file['pages']*info['unit'],
          '实际页数、设备、报价或条款发生变化，未下单')
    reply = link.call('confirm/'+key, dict(offer=offer, public=True, rights=True))
    return key, reply['id']


def collect(link, source, file, info, cache):
    key, oid = submit(link, source, file, info)
    check(re.fullmatch('[A-F0-9]{16}', oid))
    last = None
    while True:
        progress = link.call('status/'+key)
        check(progress['id'] == oid and progress['pages'] == file['pages']
              and progress['source'] == file['sha256'] and progress['recipient'] == info['recipient'])
        phase = progress['state']
        if phase in ('ready', 'done'):
            break
        check(phase in ('building', 'running'), '订单已暂停，请联系运营核查')
        step = (progress['rendered'], progress['finished'])
        if step != last:
            last = step
            deadline = time.monotonic()+480
            print(f"{oid} 已准备 {step[0]} 页，已解析 {step[1]}/{file['pages']} 页", file=sys.stderr, flush=True)
        check(time.monotonic() < deadline, '八分钟没有进展，请确认设备在线后重试')
        time.sleep(1.5)
    check(progress['finished'] == progress['delivery']['external'] == file['pages'] and
          progress['mills'] == file['pages']*info['unit'])
    check(not progress['review'].get('invalid') and progress['review']['pending'] == 0,
          '有页面需要人工复核，未自动验收')
    if phase == 'ready':
        check(link.call('accept/'+oid, {'version': progress['delivery']['version']})['ok'])
    md, archive = cache/(oid+'.md'), cache/(oid+'.zip')
    raw = link.call('download/'+oid, binary=True)
    md.write_bytes(raw)
    check(raw and md.read_bytes() == raw, '本地写入不完整')
    sha = digest(raw)
    check(link.call('delivery/'+oid, dict(sha256=sha, bytes=len(raw)))['ok'])
    archive.write_bytes(link.call('knowledge/'+oid, binary=True))
    proof = knowledge_verify.verify(archive)
    with ZipFile(archive) as bundle:
        check(proof['pages'] == file['pages'] and bundle.read('original/accepted.md') == raw)
    return dict(oid=oid, md=md, knowledge=archive, result_sha256=sha, flagged=progress['review']['flagged'])


def run(args):
    source = args.source.expanduser().absolute()
    link = Link(args.invitation.expanduser(), 'customer')
    output = (args.output or source.with_name('HanDocs-'+link.session[:10])).expanduser().absolute()
    check(not output.is_symlink() and not output.exists() and output.parent.is_dir()
          and not output.resolve().is_relative_to(source.resolve()), '请在输入目录外指定一个尚不存在的结果目录')
    plan, unique, ready, allowed = prepare(link, source, output)
    info = plan['offer']
    code = confirmation(plan)
    if args.action == 'plan':
        advice = recommendation(plan['pages'], max(f['pages'] for f in unique.values()),
                                max(f['size'] for f in unique.values()),
                                complete=not plan['inventory']['issues'])
        return dict(mode='edge', recommendation=advice, ready=ready, withinLimits=allowed, offer=info, files=len(plan['inventory']['files']),
                    documents=plan['documents'], pages=plan['pages'], simulatedCNY=f"{plan['mills']/1000:.3f}",
                    toSend=[dict(path=f['path'], pages=f['pages']) for f in list(unique.values())[:10]],
                    skippedPreview=plan['inventory']['issues'][:10],
                    skipped=len(plan['inventory']['issues']), bytes=plan['bytes'], expires=link.expires,
                    origin=link.origin, output=str(output), access=ACCESS, uploaded=False,
                    confirmation=code if ready else None)
    check(allowed and info['recipient'] and args.allow_public and args.confirm == code,
          '未授权、清单或报价有变化，或接单设备未就绪。请重新清点并确认')
    rows, results = [], {}
    with tempfile.TemporaryDirectory(prefix='handocs-download-') as temp:
        for file in plan['inventory']['files']:
            sha = file['sha256']
            amount = 0
            if sha not in results:
                results[sha] = collect(link, source, file, info, Path(temp).resolve())
                amount = file['pages'] * info['unit']
            rows.append(dict(file, **results[sha], mills=amount))
        delivery = skill_delivery.build(output, rows, plan['inventory']['issues'],
                                        engine=info['version'], batch=code[:16])
    return dict(delivery=delivery, verifiedDevice=info['recipient'], verifiedPages=plan['pages'],
                flagged=sum(r['flagged'] for r in results.values()), billed=False,
                orders=[r['oid'] for r in results.values()])
