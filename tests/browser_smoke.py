"""Run in a permitted browser environment with python -m http.server 8000."""
import os
from playwright.sync_api import sync_playwright, expect
with sync_playwright() as p:
    options = {}
    if os.environ.get("CHROMIUM_PATH"):
        options["executable_path"] = os.environ["CHROMIUM_PATH"]
    browser = p.chromium.launch(**options)
    for width,height in [(390,844),(821,462),(907,510),(1216,684)]:
        page = browser.new_page(viewport={"width":width,"height":height},reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("http://127.0.0.1:8000")
        expect(page.locator("#draft0 select,#draft1 select")).to_have_count(6)
        expect(page.locator(".unit")).to_have_count(6)
        expect(page.locator("#scout")).to_contain_text("Opening opponent:")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width,height)
        page.locator("#sandbox summary").click()
        page.locator("#start").click()
        page.locator("#step").click()
        expect(page.locator("#log div")).not_to_have_count(0)
        page.locator("#finish").click()
        expect(page.locator("#finish")).to_be_disabled()
        page.locator("#seed").fill("1")
        page.locator("#newrun").click()
        expect(page.locator("#start")).to_be_disabled()
        page.locator("#finish").click()
        expect(page.locator("#runstatus")).to_contain_text("Choose an evolution")
        page.locator("#rewards button").first.click()
        expect(page.locator("#runstatus")).to_contain_text("Battle 2 / 3")
        expect(page.locator("#runfight")).to_be_enabled()
        page.locator("#runfight").click()
        page.locator("#finish").click()
        page.locator("#length").select_option("6")
        page.locator("#daily").click()
        expect(page.locator("#length")).to_have_value("3")
        seed=page.locator("#seed").input_value()
        page.locator("#daily").click()
        expect(page.locator("#seed")).to_have_value(seed)
        assert not errors, errors
        page.close()
    browser.close()
print("PASS: browser smoke at four viewport sizes")
