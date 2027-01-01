"""Read-only Chrome check of the published HanDocs trial and its download bytes."""

import argparse
import hashlib
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

SITE = 'https://hanmosheng-coder.github.io/handocs/'
DOWNLOADS = Path(__file__).resolve().parents[1] / 'docs' / 'downloads' / '2.2.0-preview.2'
SUMS = 'SHA256SUMS.txt'
LINKS = {
    'HanDocs-2.2-Online-Mac-arm64.dmg': '下载 Mac 版',
    'HanDocs-2.2-Online-Windows-x64.exe': '下载 Windows 版',
    SUMS: '下载 SHA-256 校验清单',
}


def verify_hashes(files):
    expected = sorted((hashlib.sha256(data).hexdigest(), name)
                      for name, data in files.items() if name != SUMS)
    listed = sorted(tuple(line.split()) for line in files[SUMS].decode('utf-8').splitlines())
    if listed != expected:
        raise ValueError(f'{SUMS} does not match the current packages. Computed {expected}')


def check(browser, base, local, width, touch):
    issues = []

    def guard(route):
        request = route.request
        if request.method != 'GET' or not request.url.startswith(base):
            issues.append(f'Blocked {request.method} {request.url}')
            return route.abort()
        return route.continue_()

    with browser.new_context(viewport={'width': width, 'height': 844},
                             is_mobile=touch, has_touch=touch, reduced_motion='reduce',
                             accept_downloads=True, service_workers='block') as ctx:
        ctx.route('**/*', guard)
        page = ctx.new_page()
        page.set_default_timeout(20000)
        page.on('pageerror', lambda exc: issues.append(str(exc)))
        page.on('response', lambda r: issues.append(f'HTTP {r.status} {r.url}') if r.status >= 400 else None)
        loc = page.locator

        def press(link):
            if touch:
                link.tap()
            else:
                link.click()

        def layout(path):
            expect(page).to_have_url(base + path)
            expect(loc('main h1')).to_be_visible()
            over = page.evaluate('document.documentElement.scrollWidth - innerWidth')
            if over > 1:
                raise AssertionError(f'{width}px {path} overflows by {over}px')

        def navigate(name, label):
            if touch:
                press(loc('.site-menu'))
            link = loc(f'.site-nav a[href="./{name}.html"]')
            expect(link).to_have_accessible_name(label)
            press(link)
            layout(name + '.html')
            expect(loc('.site-nav [aria-current=page]')).to_have_text(label)

        page.goto(base)
        layout('')
        for name, label in [('project', '我要解析文档'), ('partner', '我要提供算力')]:
            expect(loc(f'.hero .actions a[href="./{name}.html"]')).to_have_accessible_name(label)
        navigate('enterprise', '企业方案')
        expect(loc('.release')).to_contain_text('2.2 联网测试版')
        expect(loc('.site-foot')).not_to_contain_text('1.0.0')
        start = loc('.hero .actions a[href="#download"]')
        expect(start).to_have_accessible_name('下载 HanDocs 2.2')
        expect(start).to_be_in_viewport()
        press(start)
        layout('enterprise.html#download')
        expect(loc('#download-title')).to_be_in_viewport()
        expect(loc('#download .lead')).to_contain_text('2.2 联网测试版')
        expect(loc('#download .availability')).to_contain_text('免注册试跑 4 页样例')
        expect(loc('#download a[download][href*="/2.2.0-preview.2/"]')).to_have_count(len(LINKS))
        downloaded = {}
        for name, label in LINKS.items():
            link = loc(f'#download a[download][href="./downloads/2.2.0-preview.2/{name}"]')
            expect(link).to_have_accessible_name(label)
            with page.expect_download() as capture:
                press(link)
            file = capture.value
            if file.suggested_filename != name or file.url != base + 'downloads/2.2.0-preview.2/' + name:
                raise AssertionError(f'Unexpected download {file.url} as {file.suggested_filename}')
            downloaded[name] = file.path().read_bytes()
            if not downloaded[name] or downloaded[name] != local[name]:
                raise AssertionError(f'{name} differs from {DOWNLOADS / name}')
            print(width, name, len(downloaded[name]), hashlib.sha256(downloaded[name]).hexdigest(), flush=True)
        verify_hashes(downloaded)
        press(loc('#download summary').filter(has_text='Windows 安装要求'))
        expect(loc('#download details[open]')).to_contain_text('运行库')
        press(loc('#previous summary'))
        expect(loc('#previous a[download][href="./downloads/2.1.0-preview.1/HanDocs-Linux-x64.deb"]')).to_be_visible()
        layout('enterprise.html#download')

        navigate('project', '批量解析')
        expect(loc('#prepare')).to_be_visible()
        navigate('partner', '提供算力')
        expect(loc('#billing')).to_be_visible()
        for osid, suffix in [('windows','.exe'), ('mac','.dmg')]:
            press(loc(f'[data-os="{osid}"]'))
            name = next(n for n in LINKS if n.endswith(suffix))
            expect(loc(f'#{osid}-steps a[download]')).to_have_attribute('href',f'./downloads/{DOWNLOADS.name}/{name}')
        # Load the fragment as a fresh navigation, as if opened from a shared link.
        page.goto(base + 'enterprise.html#download')
        layout('enterprise.html#download')
        expect(loc('#download-title')).to_be_in_viewport()
        press(loc('.availability a[href="#preview"]'))
        layout('enterprise.html#preview')
        for key in ('start','task','quality','community','devices'):
            press(loc(f'[data-screen="{key}"]'))
            image = loc(f'#{key} img')
            expect(image).to_be_visible()
            image.scroll_into_view_if_needed()
            image.evaluate('img => img.decode()')
            layout('enterprise.html#preview')
        press(loc('#preview a[href="./guide.html#enterprise"]'))
        layout('guide.html#enterprise')
        expect(loc('#enterprise')).to_contain_text('2.2 联网测试版')
        if issues:
            raise AssertionError(issues)
        print('PASS', width, 'touch' if touch else 'desktop', 'navigation, downloads, hashes and layout', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default=SITE, help='Site root, including any Pages project prefix')
    args = parser.parse_args()
    url = urlsplit(args.base)
    if (url.scheme not in ('https', 'http') or not url.hostname or url.username is not None
            or url.query or url.fragment):
        parser.error('Use an HTTP(S) site root without credentials, query or fragment')
    base = args.base.rstrip('/') + '/'
    print('Checking', base, flush=True)
    local = {name: (DOWNLOADS / name).read_bytes() for name in LINKS}
    verify_hashes(local)
    expect.set_options(timeout=15000)
    with sync_playwright() as pw:
        chrome = os.environ.get('HD_TEST_BROWSER')
        browser = pw.chromium.launch(executable_path=chrome) if chrome else pw.chromium.launch(channel='chrome')
        try:
            check(browser, base, local, 1360, False)
            check(browser, base, local, 390, True)
        finally:
            browser.close()


if __name__ == '__main__':
    main()
