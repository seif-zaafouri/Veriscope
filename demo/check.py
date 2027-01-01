"""Smoke-test the Pages artifact under a project subpath."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    page = browser.new_page(viewport={"width": width, "height": 850})
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(url)
    page.locator(".viewer img").wait_for()
    assert page.locator("#filename").inner_text() == "Reading-QM9.pdf"
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.fill("#q", "column labels")
    page.click("#go")
    page.get_by_text("2 / 2", exact=True).wait_for()
    page.get_by_text("Add to notes", exact=True).click()
    with page.expect_download() as download:
        page.click("#export")
    assert "Evaluation.pdf, p. 2" in download.value.path().read_text()
    page.fill("#q", "unmatchedterm")
    page.click("#go")
    page.get_by_text("No results.", exact=True).wait_for()
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory="build")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(channel="chrome")
        for width in (1440, 390):
            check(browser, f"http://127.0.0.1:{server.server_port}/site/", width)
        browser.close()
        server.shutdown()
