"""Open the page on a phone and a desktop size, and use every control."""

import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def exercise(page, port, width, shot=None):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: msg.type == "error" and errors.append(msg.text))
    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
    page.wait_for_function("document.querySelector('#t-customers').textContent !== '–'")
    assert page.locator("#people-list button").count() == 120
    assert page.locator("#picks li").count() == 6
    assert "because they bought" in page.inner_text("#picks li >> nth=0")
    assert page.locator("#weeks polyline").count() == 2
    assert page.locator("#scatter circle").count() == 700
    assert page.locator("#quality li").count() == 5
    assert page.locator("#model-rows tr").count() == 4
    assert page.locator("#rec-rows tr").count() == 3
    # The photograph and the typefaces come from the site itself.
    assert page.evaluate("document.querySelector('.shot img').naturalWidth") > 0
    assert page.evaluate("document.fonts.check('600 40px Messiri')")
    page.locator("#people-list button").nth(3).click()
    third = page.inner_text("#d-title")
    assert page.evaluate("location.hash") == "#" + third.split("#")[1]
    page.fill("#find", "14646")
    assert page.locator("#people-list button").count() == 1
    page.locator("#people-list button").first.click()
    assert "14646" in page.inner_text("#d-title")
    page.fill("#find", "1")
    page.goto(f"http://127.0.0.1:{port}/#14911", wait_until="networkidle")
    page.wait_for_function("document.querySelector('#d-title').textContent.includes('14911')")
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    if shot:
        page.fill("#find", "")
        page.goto(f"http://127.0.0.1:{port}/#12748", wait_until="networkidle")
        page.wait_for_timeout(900)
        page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
        page.wait_for_timeout(300)
        page.screenshot(path=shot)
    assert not errors, errors


if __name__ == "__main__":
    handler = partial(Quiet, directory="docs")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as http:
        Thread(target=http.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            browser = p.chromium.launch(channel=os.getenv("BROWSER_CHANNEL") or None)
            for width, height in ((390, 844), (1440, 1100)):
                tab = browser.new_page(
                    viewport={"width": width, "height": height}, device_scale_factor=1.25
                )
                shot = os.getenv("CAPTURE") and width > 1000 and "/tmp/souq-commerce-screen.png"
                exercise(tab, http.server_port, width, shot)
                print("passed", width)
                tab.close()
            browser.close()
        http.shutdown()
