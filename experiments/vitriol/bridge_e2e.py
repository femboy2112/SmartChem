"""Prove the exported handoff and the subsequently run world separately."""

import argparse
import shutil
import tempfile
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from . import bridge, core, world
from .server import LabServer
from .world_e2e import check, solve, visit, width


def project(page, button):
    with page.expect_response("**/api/bridge-run") as response:
        page.locator("#" + button).click()
    assert response.value.ok, response.value.text()
    expect(page.locator("#handoff")).to_be_visible()
    with page.expect_download() as download:
        page.locator("#save-map").click()
    saved = download.value.path().read_bytes()
    assert saved == response.value.body()
    record = world.decode(saved)
    pin = record["verification"]["record_sha256"]
    assert core.encode(bridge.replay(record, expected_sha256=pin)) == saved
    print(record["decision"], pin, flush=True)
    return record


def exercise(browser, url, out):
    errors = []
    for pixels, family in [(1390, "acetate"), (390, "exchange")]:
        page = visit(browser, url, pixels, errors)
        loc = page.locator
        loc("#family").select_option("tracer")
        assert loc("#molecule").is_hidden()
        loc("#family").select_option(family)
        loc("#molecule summary").first.click()
        loc("#dose").fill("6.5")
        if family == "acetate":
            loc("#place").select_option("2")
        before = loc("#draft").text_content()
        assert project(page, "ask-law")["decision"] == "NO_MODEL"
        assert loc("#use-stock").is_hidden()
        assert loc("#draft").text_content() == before
        assert project(page, "preview-stock")["decision"] == "ADMITTED"
        loc("#dose").fill("7")
        assert loc("#handoff").is_hidden()
        project(page, "preview-stock")
        loc("#model").select_option(index=1)
        assert loc("#handoff").is_hidden()
        receipt = project(page, "preview-stock")
        assert receipt["projection"]["amount"] == 7
        assert receipt["projection"]["at"] == (2 if family == "acetate" else "A")
        loc("#handoff details summary").click()
        width(page)
        page.screenshot(path=out / f"stock-{pixels}.png", full_page=True)
        loc("#use-stock").click()
        assert loc("#handoff").is_hidden() and loc("#run").is_disabled()
        raw = check(page)
        saved = solve(page, raw)
        assert world.decode(saved)["world"] == receipt["world"]
        width(page)
        page.close()
    assert not errors, errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp, LabServer(0) as server, sync_playwright() as pw:
        out = args.screenshots or Path(tmp)
        out.mkdir(parents=True, exist_ok=True)
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        print("Chromium", browser.version, flush=True)
        try:
            exercise(browser, f"http://127.0.0.1:{server.server_port}", out)
            print("Stock transfer and independent world checks passed.")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
