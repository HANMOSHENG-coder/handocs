"""Offline browser QA with 20 independently generated 500-page blank PDFs. No OCR."""
import argparse
import csv
import functools
import io
import json
import os
import shutil
import tempfile
from zipfile import ZipFile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from pypdf import PdfWriter
from playwright.sync_api import sync_playwright, expect
from inventory import inventory, FILENAME

DOCS = Path(__file__).resolve().parents[1] / "docs"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
ENTERPRISE_DOWNLOADS = (
    "HanDocs-2.2-Online-Mac-arm64.dmg", "HanDocs-2.2-Online-Windows-x64.exe",
    "SHA256SUMS.txt",
)


class Local(SimpleHTTPRequestHandler):
    def send_head(self):
        if not self.path.startswith('/handocs/'):
            return self.send_error(404)
        self.path = self.path.removeprefix('/handocs')
        return super().send_head()

    def log_message(self, *args):
        pass


def make_sample(root):
    folder = root / "source"
    folder.mkdir()
    for n in range(1, 21):
        pdf = PdfWriter()
        pdf.add_metadata({"/Title": f"Simulated manual {n}"})
        for _ in range(500):
            pdf.add_blank_page(width=595, height=842)
        pdf.write(folder / f"模拟手册-{n:02}.pdf")
    dest = root / "output"
    data = inventory(folder, dest)
    assert len(data["files"]) == 20 and data["skipped"] == 0
    assert all(r["status"] == "ready" and r["pages"] == 500 for r in data["files"])
    print("20 distinct blank PDFs × 500 pages, inventory only", flush=True)
    return dest / FILENAME


def check_downloads(page, base, *, fetch=False):
    action = page.locator('.hero .actions a[href="#download"]')
    expect(action).to_have_accessible_name("下载 HanDocs 2.2")
    expect(action).to_be_in_viewport()
    action.click()
    expect(page).to_have_url(base+"enterprise.html#download")
    expect(page.locator('#download-title')).to_be_in_viewport()
    expect(page.locator('#download .lead')).to_contain_text("2.2 联网测试版")
    expect(page.locator('#download .availability')).to_contain_text('免注册试跑 4 页样例')
    platforms = page.locator('#download .platforms')
    expect(platforms.locator('h3')).to_have_text(['Mac','Windows'])
    expect(platforms.locator('a[download]')).to_have_text(['下载 Mac 版','下载 Windows 版'])
    for step in ('打开 DMG', '双击 EXE'):
        expect(platforms).to_contain_text(step)
    links = page.locator('#download a[download][href*="/2.2.0-preview.2/"]')
    expect(links).to_have_count(len(ENTERPRISE_DOWNLOADS))
    for link, name in zip(links.all(), ENTERPRISE_DOWNLOADS):
        expect(link).to_be_visible()
        expect(link).to_have_attribute('href','./downloads/2.2.0-preview.2/'+name)
        if fetch:
            with page.expect_download() as event:
                link.click()
            assert event.value.suggested_filename == name
            downloaded = event.value.path().read_bytes()
            assert downloaded and downloaded == (DOCS / 'downloads' / '2.2.0-preview.2' / name).read_bytes()


def verify(browser, base, width, sample, save):
    ctx = browser.new_context(viewport={"width":width, "height":880}, accept_downloads=True,
                              service_workers="block", reduced_motion="reduce")
    page = ctx.new_page()
    page.set_default_timeout(4500)
    errors = []

    def guard(route):
        req = route.request
        if req.method != "GET" or not req.url.startswith(base) or "/api/" in req.url:
            errors.append(req.method + " " + req.url)
            return route.abort()
        return route.continue_()

    ctx.route("**/*", guard)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text[:180]) if m.type=="error" else None)
    page.on("response", lambda r: errors.append((r.status,r.url)) if r.status>=400 else None)
    loc = page.locator

    def layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), (width, page.url)
        expect(loc(".site-nav")).to_have_count(1)
        expect(loc("[type=password]")).to_have_count(0)

    def check_page(name):
        expect(page).to_have_url(base+name+".html")
        layout()
        for href in page.locator("a[href]").evaluate_all("els=>els.map(el=>el.getAttribute('href'))"):
            if href.startswith("https://"):
                continue
            to = urlsplit(urljoin("http://local/"+name+".html", href))
            path = DOCS / to.path.lstrip("/")
            assert path.is_file(), href
            if to.fragment:
                assert 'id="'+to.fragment+'"' in path.read_text(), href

    def visit(name):
        page.goto(base+name+".html")
        check_page(name)

    def playback(scene, label, paused):
        button = loc(scene+' .playback')
        expect(button).to_be_visible()
        expect(button).to_have_attribute('data-paused', 'true' if paused else 'false')
        expect(button).to_have_accessible_name(('播放' if paused else '暂停') + label)
        return button

    def check_film(scene, label):
        svg = loc(scene+' > svg')
        svg.scroll_into_view_if_needed()
        expect(svg).to_be_visible()
        assert svg.evaluate("el => el.getBBox().width > 0 && el.getBBox().height > 0"), scene
        button = playback(scene, label, paused=True)
        poster = svg.inner_html()
        button.click()
        playback(scene, label, paused=False)
        # Confirm that playing changes the actual drawing, not just the button.
        page.wait_for_function(
            "([selector, before]) => document.querySelector(selector).innerHTML !== before",
            arg=[scene+' > svg', poster], polling=100)
        button.click()
        playback(scene, label, paused=True)
        assert svg.evaluate("""async el => {
            const frame = el.innerHTML
            await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))
            return el.innerHTML === frame
        }"""), scene

    def get_file(selector):
        with page.expect_download() as event:
            page.click(selector)
        return event.value.path().read_bytes()

    def get_csv(selector):
        return list(csv.reader(io.StringIO(get_file(selector).decode("utf-8-sig"))))

    try:
        visit('index')
        if width < 780:
            loc('.site-menu').click()
            expect(loc('.site-nav')).to_be_visible()
            page.keyboard.press('Escape')
            expect(loc('.site-nav')).to_be_hidden()
        expect(loc('.site-nav [aria-current=page]')).to_have_attribute('href', './index.html')
        expect(loc('.hero h1')).to_contain_text('大批量文档解析')
        expect(loc('.hero p')).to_contain_text('MinerU')
        expect(loc('a[href="./project.html#prepare"]')).to_be_visible()
        for dest, action, heading in [('project', '我要解析文档', '我有大量文档'),
                                      ('partner', '我要提供算力', '我有闲置算力')]:
            link = f'a[href="./{dest}.html"]'
            expect(loc('.hero .actions '+link)).to_have_accessible_name(action)
            expect(loc('#join '+link+' h2')).to_have_text(heading)
            expect(loc('#join '+link+' .action')).to_be_visible()
        expect(loc('#delivery .formats li')).to_have_text(['Markdown', 'JSONL', 'Obsidian'])
        # Keep onboarding tests and the interactive reader off the homepage.
        expect(loc('body')).not_to_contain_text('试单')
        expect(loc('#examples, [data-sheet], a[href$="#examples"]')).to_have_count(0)
        expect(loc('#manuscript, [data-format], script[src$="sample/pages.js"]')).to_have_count(0)
        expect(loc('.facts,#evidence,a[href$="#evidence"]')).to_have_count(0)
        expect(loc('body')).not_to_contain_text('内测进展')
        expect(loc('body')).not_to_contain_text('我们实际跑过多少页')
        films = [('#network', '并行解析演示'), ('#outputs', '交付成果演示')]
        for scene, label in films:
            check_film(scene, label)
        page.emulate_media(reduced_motion='no-preference')
        page.reload()
        for scene, label in films:
            playback(scene, label, paused=False)
        page.emulate_media(reduced_motion='reduce')
        for scene, label in films:
            playback(scene, label, paused=True)
        layout()
        loc('#delivery a.sample-link[href="./examples.html"]').click()
        check_page('examples')
        expect(loc('#batch')).to_be_visible()
        expect(loc('#manuscript table')).to_contain_text('268.2 kPa')
        loc('#nextPage').click()
        expect(loc('#bookLocation')).to_contain_text('第 2 页')
        loc('#pageNo').fill('42')
        loc('#pageNo').press('Enter')
        expect(loc('#manuscript')).to_contain_text('CL5283764')
        loc('#sourceMode').click()
        expect(loc('#manuscript pre')).to_contain_text('## 第 42 页')
        expect(loc('#manuscript pre')).to_contain_text('| 回水温度 | 24.1°C |')
        loc('#sourceMode').click()
        loc('#pageNo').fill('999')
        loc('#pageNo').press('Enter')
        expect(loc('#nextPage')).to_be_disabled()
        expect(loc('#pageNo')).to_have_value('100')
        for n, name in [('1', 'TN5544330'), ('2','EC8215409')]:
            loc('#book').select_option(n)
            expect(loc('#pageNo')).to_have_value('1')
            expect(loc('#manuscript')).to_contain_text(name)
            layout()
        for kind, download in [('batch','batch.zip'),('checklist','review.csv'),('library','knowledge.zip')]:
            loc('[data-format="'+kind+'"]').click()
            expect(loc('.paper-panel:visible')).to_have_count(1)
            expect(loc('#'+kind)).to_be_visible()
            if base.startswith('http'):
                assert get_file('#'+kind+' a[download]')==(DOCS/'sample'/download).read_bytes()
            layout()
        for n, excerpt in enumerate(['31.2 kW','75.7','20.9']):
            loc('.note-index button').nth(n).click()
            expect(loc('#excerpt > div:visible')).to_contain_text(excerpt)
        visit('project')
        # Both actions are available without expanding a disclosure, even on a phone.
        copy = loc('#ai [data-skill-copy=inventory]')
        expect(copy).to_be_in_viewport()
        expect(loc('#ai a[download]')).to_be_in_viewport()
        expect(loc('#prepare a,#prepare button')).to_have_count(2)
        expect(loc('#prepare input,#prepare textarea,#prepare .choice-bar')).to_have_count(0)
        expect(loc('body')).not_to_contain_text('$handocs')
        # Exercise both clipboard paths without touching the tester's own clipboard.
        page.evaluate("""() => { Object.defineProperty(navigator, 'clipboard', {
            configurable: true, value: { writeText: async t => {window.copied = t} }
        }) }""")
        copy.click()
        expect(loc('#copyStatus')).to_contain_text('已复制')
        instruction = page.evaluate("window.copied")
        assert '$handocs ' in instruction and '先问我' in instruction and '本机清点' in instruction
        assert '客户邀请文件路径' in instruction and '等我确认再上传' in instruction and '下载 ZIP' in instruction
        expect(loc('body')).not_to_contain_text('$handocs')
        page.evaluate("() => { navigator.clipboard.writeText = async () => { throw new Error('denied') } }")
        copy.click()
        expect(loc('#copyStatus')).to_contain_text('剪贴板')
        expect(loc('body')).not_to_contain_text('$handocs')
        expect(copy).to_have_text('复制指令')
        layout()
        expect(loc('#price')).to_have_text('¥100.00')
        expect(loc('#duration')).to_contain_text('小时')
        expect(loc('#records')).to_be_hidden()
        # Show the opt-in external suggestion only for complete, eligible inventories.
        tip = loc('#minerTip')
        expect(tip).to_be_hidden()
        expect(tip.locator('a')).to_have_attribute('href', 'https://mineru.net/OpenSourceTools/Extractor')
        expect(tip.locator('a')).to_have_attribute('rel', 'noreferrer')
        def review(pages, *, size=500, skipped=0, unreadable=False):
            files = [dict(path=f'{i}.pdf', status='ready', pages=n, bytes=size) for i,n in enumerate(pages)]
            if unreadable:
                files.append(dict(path='locked.pdf', status='encrypted', pages=None, bytes=size))
            body = dict(schema='handocs.inventory.v1', files=files, skipped=skipped)
            loc('#sourceFile').set_input_files({"name":"pages.json","mimeType":"application/json",
                                               "buffer":json.dumps(body).encode()})
            expect(loc('#inventory')).to_have_attribute('aria-busy','false')
            expect(loc('#numPages')).to_have_text(f'{sum(pages):,} 页')
        review([600,600,600,199], size=200_000_000)
        expect(tip).to_be_visible()
        layout()
        loc('#manual').click()
        expect(tip).to_be_hidden()
        loc('#manual').click()
        expect(tip).to_be_visible()
        review([600,600,600,200])
        expect(tip).to_be_hidden()
        review([601])
        expect(tip).to_be_hidden()
        review([1], size=200_000_001)
        expect(tip).to_be_hidden()
        review([1])
        expect(tip).to_be_visible()
        review([1], skipped=1)
        expect(tip).to_be_hidden()
        review([2], unreadable=True)
        expect(tip).to_be_hidden()
        review([])
        expect(tip).to_be_hidden()
        loc('#demo').click()
        expect(loc('#origin')).to_have_text('示例数据')
        expect(tip).to_be_hidden()
        expect(loc('#numWarn')).to_have_text('3 份')
        loc('#issues').click()
        loc('[data-filter=check]').click()
        expect(loc('.entry')).to_have_count(3)
        loc('#query').fill('合订本')
        expect(loc('.entry')).to_have_count(1)
        loc('#sourceFile').set_input_files(sample)
        expect(loc('#origin')).to_have_text('本机 JSON')
        expect(loc('#numPages')).to_have_text('10,000 页')
        expect(loc('#numBatches')).to_have_text('4 轮')
        expect(loc('#numWarn')).to_have_text('0 份')
        loc('#records summary').click()
        loc('#next').click()
        expect(loc('#list')).to_contain_text('模拟手册-06.pdf')
        layout()
        rows = get_csv('#download')
        assert len(rows)==21 and [r[5] for r in rows[1:]] == [str(i//5+1) for i in range(20)]
        assert sum(int(r[2]) for r in rows[1:]) == 10000 and len({r[1] for r in rows[1:]})==20
        if save:
            save.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(sample,save/FILENAME)
            with (save/'万页清点-排批表.csv').open('w',encoding='utf-8-sig',newline='') as fp:
                csv.writer(fp).writerows(rows)
        def fake(path):
            data = json.loads(sample.read_bytes())
            data["files"][0]["path"] = path
            loc('#sourceFile').set_input_files({"name":"test.json","mimeType":"application/json",
                                                "buffer":json.dumps(data).encode()})
        fake("../one.pdf")
        expect(loc('#error')).to_be_visible()
        expect(loc('#numTotal')).to_have_text('20 份')
        fake('=A2,3.pdf')
        expect(loc('#error')).to_be_hidden()
        loc('#records summary').click()
        assert get_csv('#download')[1][1]=="'=A2,3.pdf"
        data = json.loads(get_file('#exportList'))
        assert data['files'][0]['path']=='=A2,3.pdf' and 'batch' not in data['files'][0]
        assert b'=A2,3.pdf' not in get_file('#savePlan')
        loc('#startOver').click()
        expect(loc('#records')).to_be_hidden()
        expect(loc('#origin')).to_have_text('手动试算')
        loc('#fileN').fill('200')
        expect(loc('#summary')).to_contain_text('100,000')
        expect(loc('#summary')).to_contain_text('40 轮')
        assert len(get_csv('#blank'))==201
        loc('#estimates summary').click()
        loc('#units').fill('10')
        expect(loc('#floor')).to_contain_text('10 台')
        loc('#rate').fill('0.003')
        expect(loc('#price')).to_have_text('¥300.00')
        loc('#slow').fill('1')
        expect(loc('#savePlan')).to_be_disabled()
        expect(loc('#duration')).to_have_text('—')
        loc('#resetModel').click()
        expect(loc('#price')).to_have_text('¥1,000.00')
        expect(loc('#savePlan')).to_be_enabled()
        if base.startswith('http'):
            loc('#folder').set_input_files(str(sample.parent.parent/'source'))
            expect(loc('#origin')).to_have_text('本机文件', timeout=15000)
            expect(loc('#numPages')).to_have_text('10,000 页')
            expect(loc('#price')).to_have_text('¥100.00')
            loc('#manual').click()
            expect(loc('#price')).to_have_text('¥1,000.00')
            loc('#manual').click()
            expect(loc('#price')).to_have_text('¥100.00')
            archive = io.BytesIO()
            with ZipFile(archive, 'w') as z:
                z.write(DOCS/'sample'/'inspection.pdf', '资料/扫描.pdf')
                z.writestr('资料/空.pdf', b'')
            loc('#files').set_input_files({"name":"清点.zip","mimeType":"application/zip",
                                            "buffer":archive.getvalue()})
            expect(loc('#numTotal')).to_have_text('2 份')
            expect(loc('#numPages')).to_have_text('2 页')
            expect(loc('#numWarn')).to_have_text('1 份')
            expect(loc('#price')).to_have_text('¥0.02')
            expect(tip).to_be_hidden()
            loc('#issues').click()
            expect(loc('#list')).to_contain_text('清点.zip/资料/空.pdf')
            loc('#files').set_input_files({"name":"失败.zip","mimeType":"application/zip","buffer":b"bad zip"})
            expect(loc('#error')).to_contain_text('上次的清单已保留')
            expect(loc('#price')).to_have_text('¥0.02')
            # A browser drag of a local PDF uses the same path as the file pickers.
            drag = page.evaluate_handle("""bytes=>{
                const dt=new DataTransfer()
                dt.items.add(new File([new Uint8Array(bytes)], "本机.pdf", {type:"application/pdf"}))
                return dt
            }""", list((DOCS/'sample'/'inspection.pdf').read_bytes()))
            loc('#drop').dispatch_event('drop', {"dataTransfer":drag})
            expect(loc('#numTotal')).to_have_text('1 份')
            expect(loc('#numPages')).to_have_text('2 页')
            expect(tip).to_be_visible()
            loc('#records summary').click()
            local_file = get_file('#exportList')
            loc('#sourceFile').set_input_files({"name":"清点.json","mimeType":"application/json",
                                                 "buffer":local_file})
            expect(loc('#origin')).to_have_text('本机 JSON')
            expect(loc('#numPages')).to_have_text('2 页')
            assert get_file('#ai a[download]')==(DOCS/'handocs-skill.zip').read_bytes()
        layout()
        visit('partner')
        for os_id in ['mac','linux','windows']:
            loc('[data-os="'+os_id+'"]').click()
            expect(loc('[data-panel="'+os_id+'"]')).to_be_visible()
            expect(loc('[data-steps="'+os_id+'"]')).to_be_visible()
            layout()
        expect(loc('#billing')).to_contain_text('0.006')
        expect(loc('#examples .proof')).to_be_hidden()
        loc('#examples summary').click()
        expect(loc('#examples .proof')).to_be_visible()
        for i,needle in [(2,'835267'),(1,'742619')]:
            loc(f'[data-sheet="{i}"]').click()
            expect(loc("#resultText")).to_contain_text(needle)
            loc('#scan').evaluate("e=>e.decode()")
        if base.startswith("http"):
            for ext in ['md','pdf']:
                assert get_file(f'a[download][href$=".{ext}"]')==(DOCS/"sample"/("inspection."+ext)).read_bytes()
        layout()
        loc('#examples summary').click()
        loc('#billing a[href="#examples"]').click()
        expect(loc('#examples .proof')).to_be_visible()
        page.reload()
        expect(loc('#examples .proof')).to_be_visible()
        assert loc('.site-nav a').all_text_contents() == ['首页','批量解析','提供算力','企业方案','技术文档']
        if width <= 790:
            loc('.site-menu').click()
        loc('.site-nav a[href="./enterprise.html"]').click()
        check_page('enterprise')
        expect(loc('.site-nav [aria-current=page]')).to_have_text('企业方案')
        expect(loc('.release a[href="#download"]')).to_contain_text('2.2 联网测试版')
        expect(loc('.site-foot')).not_to_contain_text('1.0.0')
        expect(loc('.site-foot')).not_to_contain_text('邀请内测')
        check_downloads(page,base,fetch=base.startswith('http') and width==390)
        loc('.availability a[href="#preview"]').click()
        expect(loc('#preview-title')).to_be_in_viewport()
        for screen in ('start','task','quality','community','devices'):
            button = loc(f'[data-screen="{screen}"]')
            button.click()
            expect(button).to_have_attribute('aria-pressed','true')
            expect(loc('#preview figure:visible')).to_have_count(1)
            image = loc(f'#{screen} img')
            expect(image).to_be_visible()
            image.scroll_into_view_if_needed()
            image.evaluate("img => img.decode()")
            assert image.evaluate("img => img.naturalWidth >= 1000")
            layout()
        expect(loc('#start figcaption')).to_contain_text('无需注册')
        loc('#download summary').filter(has_text='Windows 安装要求').click()
        expect(loc('#download details[open]')).to_contain_text('运行库')
        loc('#previous summary').click()
        expect(loc('#previous a[download][href="./downloads/2.1.0-preview.1/HanDocs-Linux-x64.deb"]')).to_be_visible()
        layout()
        loc('#download .jump').click()
        expect(loc('#pilot-title')).to_be_in_viewport()
        expect(loc('#pilot')).to_contain_text('创建企业')
        expect(loc('#pilot')).to_contain_text('加入企业')
        loc('button[data-shift=day]').click()
        expect(loc('#office .done')).to_be_hidden()
        expect(loc('#shift-note')).to_contain_text('暂停')
        loc('button[data-shift=night]').click()
        expect(loc('#office .done')).to_be_visible()
        expect(loc('#nights')).to_have_text('9')
        expect(loc('#throughput')).to_have_text('59,904')
        loc('#host-rate').fill('80')
        expect(loc('#throughput')).to_have_text('38,400')
        loc('#bandwidth').fill('1')
        expect(loc('#throughput')).to_have_text('7,847')
        loc('[data-preset=archive]').click()
        expect(loc('#throughput')).to_have_text('59,904')
        expect(loc('#batches')).to_contain_text('1,000 批')
        loc('[data-preset=small]').click()
        expect(loc('#nights')).to_have_text('1')
        expect(loc('#batches')).to_contain_text('单批')
        for field, value in [('count','100'),('length','1.5'),('nodes','1'),
                             ('rate','1'),('hours','2.5'),('usage','50')]:
            loc('#'+field).fill(value)
        expect(loc('#nights')).to_have_text('2')
        loc('#count').fill('101')
        expect(loc('#nights')).to_have_text('3')
        loc('#usage').fill('0')
        expect(loc('#invalid')).to_contain_text('有效利用率')
        expect(loc('#totals')).to_be_hidden()
        loc('[data-preset=archive]').click()
        expect(loc('#nights')).to_have_text('9')
        # Do not alter the user's clipboard during this browser test.
        page.evaluate("Object.defineProperty(navigator, 'clipboard', {value:undefined})")
        loc('#copy').click()
        expect(loc('#fallback')).to_be_visible()
        for term in ('2.2 联网测试版','设备邀请.json','打开 DMG','核对设备编号'):
            assert term in loc('#fallback').input_value()
        layout()
        visit('guide')
        loc('#guideQuery').fill('2.2 排班')
        loc('#manual-results a[href="#enterprise"]').click()
        expect(loc('#enterprise')).to_contain_text('临时开放')
        expect(loc('#enterprise a[href="./enterprise.html#preview"]')).to_be_visible()
        layout()
        loc('#guideQuery').fill('受邀远程解析')
        loc('#manual-results a[href="#remote"]').click()
        expect(loc('#remote')).to_contain_text('客户邀请.json')
        expect(loc('#remote a[href="#skill"]')).to_be_visible()
        expect(loc('#skill a[download]')).to_have_attribute('href', './handocs-skill.zip')
        page.evaluate("""() => { Object.defineProperty(navigator, 'clipboard', {
            configurable: true, value: { writeText: async t => {window.copied = t} }
        }) }""")
        for task, expected in [('remote', '等我确认再上传'), ('inventory', '本机清点'),
                               ('organize', '交付索引')]:
            btn = loc(f'[data-skill-copy="{task}"]')
            btn.click()
            expect(btn).to_contain_text('已复制')
            text = page.evaluate('window.copied')
            assert expected in text and '先问我' in text and '$handocs ' in text
            if task == 'inventory':
                assert text == instruction
            if task == 'remote':
                assert '邀请文件' in text and '下载 ZIP' in text
            expect(loc('body')).not_to_contain_text('$handocs')
            layout()
        expect(loc('#remote a[download]')).to_have_count(0)
        loc('#guideQuery').fill('409')
        expect(loc('#manual-results')).to_contain_text('常见故障')
        loc('#manual-results a[href="#troubleshoot"]').click()
        expect(page).to_have_url(base+"guide.html#troubleshoot")
        layout()
        assert not errors, errors
        print("PASS",urlsplit(base).scheme,width,"navigation, animations, samples, 10000-page CSV, enterprise, guides",flush=True)
    finally:
        ctx.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--save",type=Path,help="optional new directory for synthetic inventory and CSV")
    args=parser.parse_args()
    if args.save and args.save.exists():
        parser.error("use a new directory for the synthetic report")
    with tempfile.TemporaryDirectory() as tmp:
        sample=make_sample(Path(tmp).resolve())
        handler=functools.partial(Local,directory=str(DOCS))
        with ThreadingHTTPServer(("127.0.0.1",0),handler) as server, sync_playwright() as pw:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            try:
                browser=pw.chromium.launch(executable_path=os.getenv('HD_TEST_BROWSER') or
                                          (str(CHROME) if CHROME.exists() else None))
                verify(browser,DOCS.as_uri()+"/",1360,sample,args.save)
                base=f"http://127.0.0.1:{server.server_port}/handocs/"
                for width in (390,320,1024):
                    verify(browser,base,width,sample,None)
                with browser.new_context(java_script_enabled=False,accept_downloads=True,
                                         viewport={"width":320,"height":780},reduced_motion="reduce") as ctx:
                    page=ctx.new_page()
                    page.set_default_timeout(4500)
                    page.goto(base+'enterprise.html')
                    check_downloads(page,base,fetch=True)
                    print("PASS enterprise downloads without JavaScript",flush=True)
                browser.close()
            finally:
                server.shutdown()


if __name__=="__main__":
    main()
