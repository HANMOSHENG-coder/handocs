"""Offline browser test of the local reader. Does not submit orders or run OCR."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import os
from pathlib import Path
from threading import Thread
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from playwright.sync_api import sync_playwright
from pypdf import PdfWriter

DOCS = Path(__file__).resolve().parents[1] / 'docs'
CHROME = Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')


def pdf(pages, protected=False):
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=595, height=842)
    if protected:
        writer.encrypt('browser-test')
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def archive(entries, method=ZIP_DEFLATED):
    result = BytesIO()
    with ZipFile(result, 'w', compression=method) as z:
        for name, data in entries:
            z.writestr(name, data)
    return result.getvalue()


class Local(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def local():
    handler = partial(Local, directory=str(DOCS))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f'http://127.0.0.1:{server.server_port}/'
        finally:
            server.shutdown()


def run(page):
    page.evaluate("""() => {
        const loader = document.createElement('input')
        loader.type='file'
        loader.multiple=true
        loader.id='readerTest'
        document.body.appendChild(loader)
    }""")

    def read(files, abort=False):
        page.locator('#readerTest').set_input_files([
            dict(name=path, buffer=data, mimeType='application/octet-stream') for path, data in files])
        return page.evaluate("""async abort => {
            const entries = [...document.querySelector('#readerTest').files].map(file=>({file,path:file.name}))
            const control = new AbortController()
            const progress = []
            try {
                const result = await HanReader.read(entries, {
                    signal:control.signal,
                    onProgress(info) {
                        progress.push(info)
                        if(abort)control.abort()
                    }
                })
                return {progress,...result}
            } catch(e) {return {error:e.message,name:e.name}}
        }""", abort)

    sample = (DOCS / 'sample' / 'inspection.pdf').read_bytes()
    link = ZipInfo('link.pdf')
    link.create_system = 3
    link.external_attr = 0o120777 << 16
    compressed = archive([('项目/样本.PDF', sample), ('空.pdf', b''), ('加密.pdf', pdf(1, True)),
                          ('无效.pdf', b'broken'), ('里面.zip', b''), ('说明.txt', b''),
                          (link, b'another.pdf')])
    files = [('样本.pdf', sample), ('包.zip', compressed), ('大文档.PDF', pdf(1001)),
             ('普通.zip', archive([('2.pdf', pdf(4))], ZIP_STORED)), ('说明.md', b'')]
    result = read(files)
    assert result.get('schema') == 'handocs.inventory.v1', result
    assert result['skipped'] == 2
    assert result['progress'][-1]['done'] == result['progress'][-1]['total'] == 7
    items = {f['path']: (f['status'], f['pages']) for f in result['files']}
    assert items == {
        '样本.pdf': ('ready', 2),
        '包.zip/项目/样本.PDF': ('ready', 2),
        '包.zip/空.pdf': ('empty', 0),
        '包.zip/加密.pdf': ('encrypted', None),
        '包.zip/无效.pdf': ('unreadable', None),
        '普通.zip/2.pdf': ('ready', 4),
        '大文档.PDF': ('too_many_pages', 1001),
    }, items
    assert read(files, True)['name'] == 'AbortError'
    assert 'error' in read([('坏.zip', b'invalid')])
    assert 'error' in read([('异常.zip', archive([('../test.pdf', sample)]))])
    assert 'error' in read([('重复.pdf', sample), ('重复.pdf', sample)])
    assert read([('说明.md', b'')])['files'] == []
    damaged = archive([('a.pdf', sample)], ZIP_STORED).replace(sample, sample.replace(b'%PDF-', b'%pdf-', 1))
    assert read([('CRC.zip', damaged)])['files'][0]['status'] == 'unreadable'
    # The same PDF name inside two subdirectories must stay distinct.
    half = pdf(500)
    books = archive([(f'手册/{i:02}/1.pdf', half) for i in range(20)])
    pages = read([('手册.zip', books)])['files']
    assert len(pages) == 20 and sum(item['pages'] for item in pages) == 10000
    assert all(item['status'] == 'ready' for item in pages)
    print('PASS 本地 PDF、中文压缩和存储 ZIP、异常文件、取消、20 × 500 空白页清点')


if __name__ == '__main__':
    with local() as base, sync_playwright() as pw:
        chromium = os.getenv('HD_TEST_BROWSER') or (str(CHROME) if CHROME.exists() else None)
        browser = pw.chromium.launch(executable_path=chromium)
        ctx = browser.new_context(service_workers='block')
        page = ctx.new_page()
        unexpected = []

        def guard(route):
            if route.request.method == 'GET' and route.request.url.startswith(base):
                return route.continue_()
            unexpected.append(route.request.url)
            return route.abort()

        ctx.route('**/*', guard)
        page.on('pageerror', lambda err: unexpected.append(str(err)))
        page.goto(base + 'project.html')
        run(page)
        assert not unexpected, unexpected
        browser.close()
