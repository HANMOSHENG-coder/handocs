"""Offline browser QA with 20 independently generated 500-page blank PDFs. No OCR."""
import argparse
import csv
import functools
import io
import json
import os
import shutil
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from pypdf import PdfWriter
from playwright.sync_api import sync_playwright, expect
from inventory import inventory, FILENAME

DOCS = Path(__file__).resolve().parents[1] / "docs"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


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

    def visit(name):
        page.goto(base+name+".html")
        layout()
        for href in page.locator("a[href]").evaluate_all("els=>els.map(el=>el.getAttribute('href'))"):
            if href.startswith("https://"):
                continue
            to = urlsplit(urljoin("http://local/"+name+".html", href))
            path = DOCS / to.path.lstrip("/")
            assert path.is_file(), href
            if to.fragment:
                assert 'id="'+to.fragment+'"' in path.read_text(), href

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
        loc('[data-tab=missing]').click()
        expect(loc('#records')).to_contain_text('加密')
        loc('[data-tab=delivered]').click()
        expect(loc('#records')).to_contain_text('197')
        for i,needle in [(2,'835267'),(1,'742619')]:
            loc(f'[data-sheet="{i}"]').click()
            expect(loc("#resultText")).to_contain_text(needle)
            loc('#scan').evaluate("e=>e.decode()")
        if base.startswith("http"):
            for ext in ['md','pdf']:
                assert get_file(f'a[download][href$=".{ext}"]')==(DOCS/"sample"/("inspection."+ext)).read_bytes()
        visit('project')
        expect(loc('#numWarn')).to_have_text('3 份')
        loc('[data-filter=check]').click()
        expect(loc('.entry')).to_have_count(3)
        loc('#query').fill('合订本')
        expect(loc('.entry')).to_have_count(1)
        loc('#sourceFile').set_input_files(sample)
        expect(loc('#origin')).to_have_text('本机 JSON')
        expect(loc('#numPages')).to_have_text('10,000 页')
        expect(loc('#numBatches')).to_have_text('4 轮')
        expect(loc('#numWarn')).to_have_text('0 份')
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
        assert get_csv('#download')[1][1]=="'=A2,3.pdf"
        loc('#startOver').click()
        expect(loc('#numTotal')).to_have_text('23 份')
        loc('[data-use=ai]').click()
        expect(loc('#prompt')).to_be_visible()
        loc('#fileN').fill('200')
        expect(loc('#summary')).to_contain_text('100,000')
        expect(loc('#summary')).to_contain_text('40 轮')
        assert len(get_csv('#planner button'))==201
        loc('#estimates summary').click()
        loc('#units').fill('10')
        expect(loc('#floor')).to_contain_text('10 台')
        layout()
        visit('partner')
        for os_id in ['mac','linux','windows']:
            loc('[data-os="'+os_id+'"]').click()
            expect(loc('[data-panel="'+os_id+'"]')).to_be_visible()
            expect(loc('[data-steps="'+os_id+'"]')).to_be_visible()
            layout()
        expect(loc('#billing')).to_contain_text('0.006')
        visit('guide')
        loc('#guideQuery').fill('409')
        expect(loc('#manual-results')).to_contain_text('常见故障')
        loc('#manual-results a[href="#troubleshoot"]').click()
        expect(page).to_have_url(base+"guide.html#troubleshoot")
        layout()
        assert not errors, errors
        print("PASS",urlsplit(base).scheme,width,"navigation, controls, 10000-page CSV, guides",flush=True)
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
                for width in (390,320,1024):
                    verify(browser,f"http://127.0.0.1:{server.server_port}/handocs/",width,sample,None)
                browser.close()
            finally:
                server.shutdown()


if __name__=="__main__":
    main()
