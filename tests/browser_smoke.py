"""Optional local browser smoke test. Start python -m http.server 8000 first."""
from playwright.sync_api import sync_playwright, expect
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":390,"height":844})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://127.0.0.1:8000")
    expect(page.locator("select")).to_have_count(6)
    page.locator("#start").click()
    page.locator("#step").click()
    expect(page.locator("#log div")).not_to_have_count(0)
    page.locator("#finish").click()
    expect(page.locator("#finish")).to_be_disabled()
    page.locator("#newrun").click()
    page.locator("#runfight").click()
    expect(page.locator("#start")).to_be_disabled()
    page.locator("#finish").click()
    expect(page.locator("#start")).to_be_enabled()
    assert any(s in page.locator("#runstatus").inner_text() for s in ("reward","lost"))
    if page.locator("#rewards button").count():
        page.locator("#rewards button").first.click()
        expect(page.locator("#runstatus")).to_contain_text("Round 2")
    assert not errors, errors
    browser.close()
print("PASS: browser smoke")
