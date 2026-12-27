"""Optional local browser smoke test; requires Playwright plus Chromium."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
p=Path("examples/reports/inconsistent/review.html").resolve()
with sync_playwright() as pw:
    opts={"headless":True}
    if os.getenv("CHROMIUM_PATH"): opts["executable_path"]=os.environ["CHROMIUM_PATH"]
    browser=pw.chromium.launch(**opts)
    page=browser.new_page(viewport={"width":1440,"height":1100},accept_downloads=True)
    errors=[]
    page.on("pageerror",lambda err:errors.append(str(err)))
    page.goto(p.as_uri())
    assert page.locator("h1").text_content()=="Student Research Assessment Agent"
    assert page.locator("#export").is_disabled()
    assert page.locator("tbody tr:visible").count()==11
    page.locator("#filter").select_option("inconsistent")
    assert page.locator("tbody tr:visible").count()==1
    assert "saved evidence count: 18" in page.locator("tbody tr:visible").inner_text()
    page.locator("#filter").select_option("all")
    if os.getenv("REVIEW_SCREENSHOT"): page.screenshot(path=os.environ["REVIEW_SCREENSHOT"],full_page=True)
    for score in page.locator(".score").all(): score.fill("0")
    assert page.locator("#export").is_disabled()
    page.locator("#approve").check()
    assert page.locator("#export").is_enabled()
    with page.expect_download() as d:
        page.locator("#export").click()
    csv=d.value.path().read_text()
    assert "criterion_id,approved_points,max_points,approval" in csv
    assert len(csv.splitlines())==12
    page.locator(".score").first.fill("1")
    assert not page.locator("#approve").is_checked() and page.locator("#export").is_disabled()
    assert not errors, errors
    print("PASS: offline dashboard, filter, approval and CSV export, revocation after edit, no JavaScript errors")
    browser.close()
