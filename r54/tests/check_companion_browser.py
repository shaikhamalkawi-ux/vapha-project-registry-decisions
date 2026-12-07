#!/usr/bin/env python3
"""Exercise the self-contained reviewer page in unprivileged headless Chromium."""
import csv
import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--browser',help='Optional installed Chromium executable; otherwise use the configured Playwright browser.')
parser.add_argument('--out',default=None)
args=parser.parse_args()
ROOT=Path(__file__).resolve().parents[1]
HTML=ROOT/'docs/doe-workflow.html'
OUT=Path(args.out).resolve() if args.out else ROOT/'results/browser'
OUT.mkdir(parents=True,exist_ok=True)
content = HTML.read_text()
data = json.loads(re.search(
    r'<script id="embedded-evidence" type="application/json">(.*?)</script>',
    content, re.S).group(1))
sides = {"AT_OR_ABOVE": "At or above 90%", "BELOW": "Below 90%",
         "UNRESOLVED": "Unresolved at 90%"}
errors = []
requests = []
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=args.browser, headless=True)
    context = browser.new_context(viewport={"width": 1280, "height": 900},
                                  device_scale_factor=1, accept_downloads=True)
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))
    page.goto(HTML.as_uri(), wait_until="load")
    assert page.locator("#official-pct").inner_text() == "100%"
    rolling_checked = fixed_checked = ledger_rows = 0
    for r in data["rolling"]:
        page.select_option("#report-quarter", r["quarter"])
        assert page.locator("#official-pct").inner_text() == r["official_display_percent"] + "%"
        assert page.locator("#official-side").inner_text() == sides[r["official_side"]]
        assert page.locator("#evidence-side").inner_text() == sides[r["side"]]
        assert r["lower_exact"] + " to " + r["upper_exact"] in page.locator("#evidence-fraction").inner_text()
        assert page.locator("#cost-warning").is_visible() == (r["quarter"] == "FY2025_Q4")
        rolling_checked += 1
    for r in data["fixed"]:
        page.select_option("#baseline-quarter", r["baseline_quarter"])
        page.select_option("#readout-quarter", r["readout_quarter"])
        page.check(f'input[name="evidence-mode"][value="{r["evidence_mode"]}"]')
        assert page.locator("#fixed-side").inner_text() == sides[r["side"]]
        assert r["lower_exact"] + " to " + r["upper_exact"] in page.locator("#fixed-exact").inner_text()
        assert page.locator("#roster-body tr").count() == int(r["n"])
        assert page.locator("#roster-body").inner_text().count("OLDER · retained statement") == int(r["retained_older_statement_count"])
        assert page.locator("#roster-body").inner_text().count("No — ID absent") == int(r["absent_in_current_report"])
        expected = [x for x in data["ledger"] if x["baseline_quarter"] == r["baseline_quarter"]
                    and x["readout_quarter"] == r["readout_quarter"]
                    and x["evidence_mode"] == r["evidence_mode"]]
        for x in expected:
            row = page.locator(f'#roster-body tr[data-pars-id="{x["pars_id"]}"]')
            assert row.count() == 1
            state = {"+": "Positive", "-": "Negative", "?": "Unresolved"}[x["state"]]
            assert row.locator("td").nth(3).inner_text() == state
            assert (x["admitted_source_quarter"].replace("_", " ") or "None admitted") in row.locator("td").nth(4).inner_text()
        fixed_checked += 1
        ledger_rows += len(expected)
    # Restore an informative baseline display for screenshots and download checks.
    page.select_option("#report-quarter", "FY2024_Q4")
    page.select_option("#baseline-quarter", "FY2024_Q4")
    page.select_option("#readout-quarter", "FY2025_Q2")
    page.check('input[value="last_observed_archive"]')
    assert page.locator("#fixed-range").inner_text() == "100%"
    page.check('input[value="current_report"]')
    with page.expect_download() as download_info:
        page.click("#download-csv")
    csv_download = download_info.value
    csv_path = OUT / csv_download.suggested_filename
    csv_download.save_as(csv_path)
    with csv_path.open() as f:
        downloaded_csv = list(csv.DictReader(f))
    assert len(downloaded_csv) == 17
    with page.expect_download() as download_info:
        page.click("#download-json")
    json_download = download_info.value
    json_path = OUT / json_download.suggested_filename
    json_download.save_as(json_path)
    assert json.loads(json_path.read_text()) == data
    page.evaluate("() => {window.__printCalls=0;window.print=()=>{window.__printCalls++};}")
    page.click("#print-view")
    page.wait_for_function("() => window.__printCalls === 1", timeout=3000)
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=str(OUT / "desktop_full.png"), full_page=True)
    page.screenshot(path=str(OUT / "desktop_top.png"))
    desktop_overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
    assert not desktop_overflow
    page.check('input[value="last_observed_archive"]')
    page.locator("#evidence-roster").screenshot(path=str(OUT / "desktop_archive_roster.png"))
    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=str(OUT / "mobile_top.png"))
    page.screenshot(path=str(OUT / "mobile_full.png"), full_page=True)
    mobile_overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
    assert not mobile_overflow
    mobile_control_fit = page.locator(".controls-row select").evaluate_all("""els => els.every(el => {
        const cell=el.closest('.control').getBoundingClientRect(),
              control=el.getBoundingClientRect(),
              container=el.closest('.controls-row').getBoundingClientRect();
        return control.left >= container.left - 0.5 && control.right <= container.right + 0.5
               && control.right <= cell.right + 0.5;
    })""")
    assert mobile_control_fit
    # Mobile controls remain usable; roster intentionally scrolls within its table container.
    page.select_option("#report-quarter", "FY2025_Q4")
    assert page.locator("#cost-warning").is_visible()
    page.select_option("#baseline-quarter", "FY2025_Q1")
    page.select_option("#readout-quarter", "FY2025_Q4")
    assert page.locator('#roster-body tr[data-pars-id="1191"]').locator("td").nth(3).inner_text() == "Unresolved"
    page.locator("#evidence-roster").scroll_into_view_if_needed()
    page.screenshot(path=str(OUT / "mobile_roster.png"))
    external = [u for u in requests if u.startswith(("http://", "https://"))]
    assert not external, external
    assert not errors, errors
    result = {"status": "PASS_BROWSER_FUNCTIONAL", "browser": browser.version,
              "browser_source": "User-supplied or Playwright-managed Chromium executable",
              "rolling_views": rolling_checked, "fixed_cohort_views": fixed_checked,
              "ledger_rows_checked": ledger_rows,
              "desktop_viewport": [1280, 900], "mobile_viewport": [390, 844],
              "page_horizontal_overflow": {"desktop": desktop_overflow, "mobile": mobile_overflow},
              "mobile_dropdowns_fit_grid": mobile_control_fit,
              "external_network_requests": external, "page_errors": errors,
              "csv_download_rows": len(downloaded_csv), "json_download_matches": True,
              "print_button_handler": True,
              "visual_screenshot_review": "Pending direct image inspection; screenshots saved."}
    (OUT / "browser_qa.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    context.close()
    browser.close()
