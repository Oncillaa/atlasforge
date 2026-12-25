"""Optional Chromium check of the actual offline demo (no web server)."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright, expect


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--chromium", help="Path to a local Chromium executable")
    args = parser.parse_args()
    path = Path(__file__).resolve().parents[1] / "demo" / "packed" / "preview.html"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        page = browser.new_page(viewport={"width": 1440, "height": 1100})
        requests, errors = [], []
        page.on("request", lambda r: requests.append(r.url))
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(path.as_uri(), wait_until="load")
        expect(page.locator(".outline")).to_have_count(12)
        expect(page.locator("li")).to_have_count(12)
        for i in range(12):
            page.locator(f'li button[data-i="{i}"]').click()
            expect(page.locator(f'.outline[data-i="{i}"]')).to_have_attribute("aria-pressed", "true")
            page.locator(f'.outline[data-i="{i}"]').click()
            expect(page.locator(f'li button[data-i="{i}"]')).to_have_attribute("aria-pressed", "true")
        page.locator("#background").select_option("light")
        expect(page.locator(".sheet")).to_have_attribute("data-background", "light")
        page.locator("#outlines").uncheck()
        expect(page.locator(".sheet")).to_have_class("sheet no-outlines")
        page.locator("#filter").fill("bits/")
        expect(page.locator("#visible-count")).to_have_text("5 / 12")
        expect(page.locator("li:visible")).to_have_count(5)
        expect(page.locator(".outline:visible")).to_have_count(5)
        page.locator("#filter").fill("NO SUCH FRAME")
        expect(page.locator("#empty")).to_be_visible()
        expect(page.locator("#visible-count")).to_have_text("0 / 12")
        page.locator("#filter").clear()
        expect(page.locator("#visible-count")).to_have_text("12 / 12")
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "mobile overflow"
        page.locator('li button[data-i="5"]').click()
        expect(page.locator("#info")).to_contain_text("bits/cursor.png")
        assert not errors, errors
        assert all(r.startswith(("file:", "data:")) for r in requests), requests
        browser.close()
    print("PASS: Chromium atlas selection, background, outlines, filter, empty state, mobile layout, no outbound requests.")


if __name__ == "__main__":
    main()
