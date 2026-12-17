"""Optional browser qualification. Run from the source checkout with Playwright installed."""

import argparse
import json
import shutil
import tempfile
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from . import core
from .server import LabServer


def exercise_comparison(page, out, first, fork, original):
    """Restore both exact records without local storage, or neither on error."""
    with page.expect_download() as result:
        page.locator("#export-pair").click()
    path = out / "comparison.json"
    result.value.save_as(path)
    archive = json.loads(path.read_bytes())
    assert archive[0] == "vitriol-comparison/1" and len(archive) == 3
    for entry, role, raw in zip(archive[1:], ("current", "baseline"), (fork, first)):
        pin = core.decode(raw)["verification"]["record_sha256"]
        assert entry == [role, pin, raw.decode()]

    fresh = page.context.browser.new_page(viewport={"width": 390, "height": 844})
    errors = []
    fresh.on("pageerror", lambda error: errors.append(str(error)))
    loc = fresh.locator
    try:
        fresh.goto(page.url)
        expect(loc("#plot svg")).to_be_visible()
        assert fresh.evaluate("localStorage.length") == 0
        requests = []
        fresh.on("request", lambda r: requests.append(r.url.split("/")[-1]))

        def upload(data):
            loc("#import").set_input_files(
                {"name": "test.json", "mimeType": "application/json", "buffer": data}
            )
            expect(loc("#run")).to_be_enabled()

        # The current member is valid. The failed baseline must prevent the
        # entire switch, including edits and any partially updated plots.
        loc("#scheme").select_option("lie")
        bad = json.loads(path.read_bytes())
        fake = core.decode(first)
        fake["verification"]["empirical"] = "PASS"
        bad[2][2] = core.encode(fake).decode()
        upload(core.encode(bad))
        expect(loc("#failure")).to_contain_text("replay mismatch")
        assert requests.count("replay") == 2
        expect(loc("#comparison")).to_be_hidden()
        expect(loc("#record-id")).to_have_text(original)
        expect(loc("#scheme")).to_have_value("lie")

        upload(path.read_bytes())
        expect(loc("#failure")).to_be_hidden()
        expect(loc("#comparison")).to_be_visible()
        expect(loc("#compared")).to_have_text(page.locator("#compared").inner_text())
        expect(loc("#legend")).to_contain_text("Baseline")
        assert requests.count("replay") == 4
        assert fresh.evaluate("document.documentElement.scrollWidth <= innerWidth")
        fresh.screenshot(path=out / "comparison-mobile.png", full_page=True)

        wrong = json.loads(path.read_bytes())
        wrong[1][1] = "0" * 64
        upload(core.encode(wrong))
        expect(loc("#failure")).to_contain_text("identifier mismatch")
        for malformed in (archive + [archive[1]], [archive[0], archive[2], archive[1]]):
            upload(core.encode(malformed))
            expect(loc("#failure")).to_contain_text("Invalid comparison")
        upload(b" " * (core.LIMIT + 1))
        expect(loc("#failure")).to_contain_text("exceeds")
        assert requests.count("replay") == 5
        with fresh.expect_download() as result:
            loc("#export-pair").click()
        assert result.value.path().read_bytes() == path.read_bytes()
        assert not errors, errors
    finally:
        fresh.close()


def exercise(page, out):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(75000)
    expect.set_options(timeout=75000)
    loc = page.locator

    def download(name):
        with page.expect_download() as result:
            loc("#export").click()
        path = out / name
        result.value.save_as(path)
        return path.read_bytes()

    def run():
        with page.expect_response("**/api/run") as response:
            loc("#run").click()
        expect(loc("#run")).to_be_enabled()
        assert response.value.status == 200, response.value.text()
        expect(loc("#failure")).to_be_hidden()

    expect(loc("#plot svg")).to_be_visible()
    first = download("davies.json")
    checked = core.replay(core.decode(first))
    assert checked["spec"] == core.demos()[0]["spec"]
    original = loc("#record-id").inner_text()
    assert checked["verification"]["record_sha256"][:12] in original
    page.screenshot(path=out / "workbench.png", full_page=True)
    for tab in ("phases", "balance", "evidence", "history"):
        loc(f'[data-tab="{tab}"]').click()
        expect(loc("#" + tab)).to_be_visible()
    expect(loc("#balance")).to_contain_text("Implicit water · inferred")
    expect(loc("#balance")).to_contain_text("Change minus flux")
    trace = loc("#vessels input").nth(1)
    trace.fill("1e-999")
    assert not trace.evaluate("e => e.checkValidity()")
    loc("#run").click()
    expect(loc("#record-id")).to_have_text(original)
    trace.fill("0")
    assert trace.evaluate("e => e.checkValidity()")
    trace.fill("0.02")
    loc("#save").click()
    loc("#fork").click()
    loc("#model").select_option("ideal")
    loc("#vessels input").first.fill("1.2")
    run()
    fork_bytes = download("fork.json")
    fork = core.decode(fork_bytes)
    assert fork["spec"]["volumes_L"]["A"] == 1.2
    assert fork["spec"]["model"] == "ideal"
    assert original in loc("#compared").inner_text()
    page.screenshot(path=out / "comparison.png", full_page=True)
    exercise_comparison(page, out, first, fork_bytes, original)
    loc("#clear").click()
    loc("#notebook").click()
    page.get_by_role("button", name="Compare", exact=True).click()
    expect(loc("#comparison")).to_be_visible()
    assert original in loc("#compared").inner_text()
    loc("#model").select_option("davies")
    with page.expect_response("**/api/replay"):
        loc("#replay").click()
    expect(loc("#notice")).to_contain_text("Replay matched")
    expect(loc("#notice")).to_contain_text("Draft changed")
    expect(loc("#model")).to_have_value("davies")
    expect(loc("#comparison")).to_be_visible()
    assert original in loc("#compared").inner_text()
    assert download("fork-replay.json") == fork_bytes
    loc("#import").set_input_files(out / "davies.json")
    expect(loc("#record-id")).to_have_text(original)
    assert download("replayed.json") == first
    fake = core.decode(first)
    fake["verification"]["empirical"] = "PASS"
    with page.expect_response("**/api/replay") as refused:
        loc("#import").set_input_files(
            {
                "name": "fake.json",
                "mimeType": "application/json",
                "buffer": core.encode(fake),
            }
        )
    assert refused.value.status == 422
    expect(loc("#failure")).to_contain_text("replay mismatch")
    assert download("preserved.json") == first
    loc("#compiler").click()
    expect(loc("#graph button").first).to_be_visible()
    loc("#graph .arrow").first.click()
    expect(loc("#graph-detail")).to_contain_text("Input atom")
    page.screenshot(path=out / "graph.png", full_page=True)
    assert loc("#route option").count() == 2
    loc("#budget").select_option("3")
    expect(loc("#search-status")).to_contain_text("INCOMPLETE")
    assert loc("#route option").count() == 1
    loc("#stock").select_option("no")
    loc("#budget").select_option("12")
    expect(loc("#search-status")).to_contain_text("EXHAUSTED")
    assert loc("#route option").count() == 1
    loc("#workbench").click()
    loc("#preset").select_option("Closed calcite")
    with page.expect_request("**/api/run"):
        loc("#run").click()
    loc("#cancel").click()
    expect(loc("#notice")).to_contain_text("Canceled")
    assert download("preserved-after-cancel.json") == first
    loc("#preset").select_option("Membrane switch")
    loc("#schedule select").nth(2).select_option("closed")
    loc("#schedule select").nth(3).select_option("sealed")
    expect(loc("#description")).not_to_contain_text("selective exchange")
    page.get_by_role("button", name="Remove last").click()
    run()
    changed = core.decode(download("custom.json"))
    assert changed["spec"]["schedule"] == core.demos()[1]["spec"]["schedule"][:1]
    for imported in (False, True):
        if imported:
            with page.expect_response("**/api/replay"):
                loc("#import").set_input_files(out / "custom.json")
            expect(loc("#run")).to_be_enabled()
        expect(loc("#title")).to_contain_text("Custom")
        expect(loc("#description")).to_contain_text("sealed")
        expect(loc("#description")).not_to_contain_text("gas export")
    for demo in core.demos()[1:]:
        loc("#reset").click()
        loc("#preset").select_option(demo["title"])
        run()
        record = core.decode(download(demo["title"] + ".json"))
        assert record["spec"] == demo["spec"]
    page.set_viewport_size({"width": 390, "height": 844})
    expect(loc("#plot svg")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.screenshot(path=out / "mobile.png", full_page=True)
    assert not errors, errors
    return {
        "initial": checked["verification"]["record_sha256"],
        "fork": fork["verification"]["record_sha256"],
        "screens": [
            "workbench.png",
            "comparison.png",
            "comparison-mobile.png",
            "graph.png",
            "mobile.png",
        ],
        "javascript_errors": errors,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, help="retain outputs in a new directory")
    args = ap.parse_args()
    with (
        tempfile.TemporaryDirectory() as tmp,
        LabServer(0) as http,
        sync_playwright() as pw,
    ):
        out = args.out or Path(tmp)
        if args.out:
            out.mkdir(parents=True)
        thread = Thread(target=http.serve_forever)
        thread.start()
        try:
            browser = pw.chromium.launch(
                executable_path=shutil.which("chromium"), headless=True
            )
            page = browser.new_page(viewport={"width": 1390, "height": 1000})
            page.goto(f"http://127.0.0.1:{http.server_port}/")
            evidence = exercise(page, out)
            print(json.dumps({"browser": browser.version, **evidence}, indent=2))
            browser.close()
        finally:
            http.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
