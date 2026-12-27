"""Exercise supplier estimates and OS-specific onboarding without a real partner account."""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


def check(page, width):
    page.set_viewport_size({"width": width, "height": 860})
    page.goto((Path(__file__).resolve().parents[1] / "docs" / "partner.html").as_uri())
    loc = page.locator
    page.set_default_timeout(3000)
    # Stub both available and unavailable clipboard cases without touching the host.
    page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
        value: { writeText: async text => { window.lastCopy = text } }, configurable: true
    }) && true""")
    for key, message in [("linux", "Linux"), ("mac", "Mac"), ("windows", "Windows")]:
        loc(f'[data-os="{key}"]').click()
        expect(loc(f'[data-panel="{key}"]')).to_be_visible()
        expect(loc(f'[data-steps="{key}"]')).to_be_visible()
        expect(loc('#requestText')).to_be_hidden()
        if key == 'windows':
            page.evaluate("() => {Object.defineProperty(navigator, 'clipboard',{value:undefined})}")
        loc('#copyRequest').click()
        expect(loc('#requestText')).to_contain_text(message)
        if key == 'windows':
            expect(loc('#copyStatus')).to_contain_text("手动复制")
        else:
            expect(loc('#copyStatus')).to_contain_text("已复制")
            assert message in page.evaluate("window.lastCopy")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    def fields(**kwargs):
        for name, value in kwargs.items():
            loc("#"+name).fill(str(value))

    def amounts(gross, expense, net):
        for name, value in [("gross", gross), ("expense", expense), ("net", net)]:
            expect(loc("#"+name)).to_have_text(value)

    # Only two hours of actual work. Standby power counts for the remaining six.
    amounts("¥3.600", "¥0.252", "¥3.348")
    fields(tasks=0)
    amounts("¥0.000", "¥0.144", "−¥0.144")
    fields(hours=0, tasks=4801)
    amounts("¥0.000", "¥0.000", "¥0.000")
    fields(hours=8)
    amounts("¥14.400", "¥0.576", "¥13.824")
    expect(loc('#capacity')).to_contain_text("4,800")
    fields(price=0, acceptance=50, tasks=3)
    amounts("¥0.003", "¥0.000", "¥0.003")
    fields(hours=0.29, speed=5, tasks=90, acceptance=100)
    expect(loc('#capacity')).to_contain_text("87 页")
    for name, value in [("price", -1), ("hours", 25), ("tasks", 0.5),
                        ("speed", ""), ("acceptance", 101), ("idleW", 0.1)]:
        fields(**{name: value})
        expect(loc('#badInput')).to_be_visible()
        amounts("—", "—", "—")
        loc('button[type=reset]').click()
        amounts("¥3.600", "¥0.252", "¥3.348")
    loc('.rules summary').click()
    loc('#billing a[href="#examples"]').click()
    expect(loc('#examples .proof')).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


if __name__ == "__main__":
    chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('HD_TEST_BROWSER') or
                                     (str(chrome) if chrome.exists() else None))
        page = browser.new_page(reduced_motion='reduce')
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        for width in (1280, 820, 390, 320):
            check(page, width)
            assert not errors, errors
            print("PASS", width, "supplier estimates, eligibility and onboarding")
        browser.close()
