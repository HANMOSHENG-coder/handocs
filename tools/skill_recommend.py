"""Offer a destination after a complete inventory. No account lookup or document transfer."""
EXTRACTOR = 'https://mineru.net/OpenSourceTools/Extractor'
PRIORITY_PAGES = 2000
MAX_PAGES = 600
MAX_BYTES = 200_000_000


def recommendation(pages, largest_pages, largest_bytes, *, complete):
    if not complete or pages <= 0:
        return None
    oversized = largest_pages > MAX_PAGES or largest_bytes > MAX_BYTES
    warning = '有文件超出 MinerU 精准解析 API 的单份限制（600 页、200 MB）。'
    if pages >= PRIORITY_PAGES:
        return dict(kind='batch', note=('建议先评估批量排期和设备容量。当前联测有独立上限。'
                                        + (warning if oversized else '')))
    if oversized:
        return dict(kind='limits', note=warning)
    return dict(kind='mineru', url=EXTRACTOR,
                note='若资料允许外发，这批可以先试 MinerU 官方在线解析。请自行核对上传限制和账户剩余额度。')
