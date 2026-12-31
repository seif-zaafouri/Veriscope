"""Run against an empty local reader with Chrome and Playwright installed."""
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def check_reader(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 880})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://127.0.0.1:8000/")
    sample = Path("docs/Reading-QM9.pdf")
    if width == 1380:
        expect(page.locator("#status")).to_contain_text("Text PDFs")
        page.locator("#picker").set_input_files(sample)
    expect(page.locator(".viewer")).to_be_visible()
    page.get_by_role("navigation").get_by_text("Search").click()
    page.locator("#q").fill("QM9 prediction error")
    page.locator("#mode").select_option("bm25")
    page.locator("#go").click()
    expect(page.locator(".excerpt").first).to_contain_text("QM9")
    expect(page.locator(".viewer")).to_be_visible()
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.mouse.move(0, 0)
    page.screenshot(path=f"preview/reader-{width}.jpg", quality=90)
    page.get_by_text("Add to notes").first.click()
    assert sample.name in page.locator("textarea").input_value()
    page.get_by_role("navigation").get_by_text("Compare").click()
    expect(page.locator("#go")).to_be_disabled()
    page.get_by_role("navigation").get_by_text("Library").click()
    page.locator("#list button:last-child").first.click()
    expect(page.locator("#tablepage")).to_be_visible()
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        for width in (1380, 390):
            check_reader(browser, width)
        browser.close()
