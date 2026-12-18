"""Playwright round trips for tracer checkpoints, including a fresh server."""

import argparse
import hashlib
import math
import shutil
import tempfile
from copy import deepcopy
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from . import core, field
from .server import LabServer


def _digest(data):
    return hashlib.sha256(core.encode(data)).hexdigest()


def _download(page, button="restart-download"):
    with page.expect_download() as download:
        page.locator("#" + button).click()
    raw = download.value.path().read_bytes()
    assert core.encode(core.decode(raw)) == raw
    return raw


def _prefix(page, completed):
    loc = page.locator
    expect(loc("#restart-state")).to_contain_text(f"{completed} of 3")
    expect(loc("#restart-resume")).to_be_enabled()
    raw = _download(page)
    progress = core.decode(raw)
    assert progress["status"] == "PAUSED" and progress["record"] is None
    assert progress["completed"] == completed and progress["total"] == 3
    assert len(progress["checkpoint"]["prefix"]) == completed
    assert (
        _digest(progress["checkpoint"])
        == progress["sha256"]
        == loc("#restart-pin").text_content()
    )
    print("paused", completed, progress["sha256"], len(raw), "bytes", flush=True)
    return raw


def _open(browser, url, width, errors):
    page = browser.new_page(viewport={"width": width, "height": 948})
    page.set_default_timeout(75000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: errors.append(r.url) if not r.url.startswith(url + "/") else None,
    )
    page.goto(url + "/field")
    expect(page.locator("#audit")).to_be_visible()
    page.locator("#restart summary").first.click()
    return page


def _select(page, raw, *, refusal=False):
    page.locator("#restart-file").set_input_files(
        {
            "name": "experiment.json",
            "mimeType": "application/json",
            "buffer": raw,
        }
    )
    expect(page.locator("#restart-import")).to_be_enabled()
    if refusal:
        expect(page.locator("#failure")).to_be_visible()
    else:
        expect(page.locator("#notice")).to_contain_text("Prefix verified")


def _prepare(page, out):
    loc = page.locator
    example = _download(page, "export")
    loc("#draft").click()
    loc("[data-tool=paint]").click()
    loc("#ink").select_option("A")
    loc("#amount").fill("0.017")
    loc("#cell-0").click()
    loc("#add").click()
    for i in (1, 2, 3):
        page.get_by_label(f"Stage {i} steps").fill("2")
    loc("#restart-start").click()
    first = _prefix(page, 1)
    # An incomplete experiment cannot replace the last complete record.
    assert _download(page, "export") == example
    progress = core.decode(first)
    spec = progress["checkpoint"]["spec"]
    assert spec["initial_mol"]["A"][0] == 0.017
    assert [stage["steps"] for stage in spec["stages"]] == [2, 2, 2]
    expected = core.encode(field.run(spec))

    # The browser refuses to silently substitute a changed draft.
    loc("#amount").fill("0.019")
    loc("#cell-0").click()
    loc("#restart-resume").click()
    expect(loc("#failure")).to_contain_text("Draft differs")
    assert _download(page) == first
    loc("#restart-load").click()
    # Exercise the UI abort path before accepting any new response.
    page.evaluate("""() => {
      document.getElementById('restart-resume').click();
      document.getElementById('cancel').click();
    }""")
    expect(loc("#notice")).to_contain_text("Cancelled")
    assert _download(page) == first
    page.reload()
    expect(loc("#audit")).to_be_visible()
    expect(loc("#restart-recover")).to_be_visible()
    expect(loc("#restart-paused")).to_be_hidden()
    loc("#restart-recover").click()
    expect(loc("#notice")).to_contain_text("Prefix verified")
    assert _download(page) == first
    loc("#restart-load").click()
    loc("#restart-resume").click()
    second = _prefix(page, 2)
    assert first != second
    assert (
        core.decode(second)["checkpoint"]["prefix"][:1]
        == progress["checkpoint"]["prefix"]
    )
    page.screenshot(path=out / "paused.png", full_page=True)
    return first, second, expected


def _mutations(page, first, second, complete):
    # Rehash an intermediate field value and its enclosing chain. This
    # change preserves endpoints, so the prefix must actually be rerun.
    original = core.decode(first)
    forged = deepcopy(original)
    cp = forged["checkpoint"]
    row = cp["prefix"][0]
    stocks = row["frames"][0]
    stocks[0] = math.nextafter(float.fromhex(stocks[0]), math.inf).hex()
    cp["tail"] = _digest(row)
    forged["sha256"] = _digest(cp)
    changed = deepcopy(original)
    changed["checkpoint"]["spec"]["initial_mol"]["A"][0] = 0.023
    changed["sha256"] = _digest(changed["checkpoint"])
    for raw in [
        core.encode(forged),
        core.encode(changed),
        complete,
        b'{"schema":"x","schema":"y"}',
        b" " * (core.LIMIT + 1),
    ]:
        _select(page, raw, refusal=True)
        assert (
            page.locator("#restart-pin").text_content() == core.decode(second)["sha256"]
        )
    assert _download(page) == second


def _recover(page, url, first, second, expected, out):
    loc = page.locator
    progress = core.decode(second)
    pin = progress["sha256"]
    # A digest copied from a file is insufficient on a fresh server.
    untrusted = page.request.post(
        url + "/api/field-advance",
        headers={"X-Vitriol": "1", "Content-Type": "application/json"},
        data=core.encode({"resume": second.decode("ascii"), "pin": pin}),
    )
    assert untrusted.status == 422 and "untrusted" in untrusted.json()["error"].lower()
    loc("#restart-expected").fill(core.decode(first)["sha256"])
    _select(page, second, refusal=True)
    expect(loc("#failure")).to_contain_text("pin mismatch")
    expect(loc("#restart-paused")).to_be_hidden()
    loc("#restart-expected").fill(pin)
    _select(page, second)
    expect(loc("#restart-state")).to_contain_text("2 of 3")
    assert _download(page) == second
    _mutations(page, first, second, expected)
    loc("#restart-load").click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=out / "recovered-mobile.png", full_page=True)
    loc("#restart-resume").click()
    expect(loc("#restart-paused")).to_be_hidden()
    expect(loc("#notice")).to_contain_text("3 stages complete")
    expect(loc("#audit")).to_be_visible()
    resumed = _download(page, "export")
    assert resumed == expected
    loc("#replay").click()
    expect(loc("#notice")).to_contain_text("Verified")
    assert _download(page, "export") == expected
    loc("#examples").click()
    loc("#sample-aqueous").click()
    expect(loc("#domain")).to_contain_text("acetic acid")
    expect(loc("#restart-start")).to_be_disabled()
    print(
        "complete",
        core.decode(resumed)["verification"]["record_sha256"],
        len(resumed),
        "bytes",
    )


def exercise(browser, out):
    errors = []
    with LabServer(0) as source:
        Thread(target=source.serve_forever, daemon=True).start()
        try:
            page = _open(
                browser, f"http://127.0.0.1:{source.server_port}", 1390, errors
            )
            first, second, expected = _prepare(page, out)
            page.close()
        finally:
            source.shutdown()
    with LabServer(0) as target:
        Thread(target=target.serve_forever, daemon=True).start()
        try:
            url = f"http://127.0.0.1:{target.server_port}"
            mobile = _open(browser, url, 390, errors)
            _recover(mobile, url, first, second, expected, out)
        finally:
            target.shutdown()
    assert not errors, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    expect.set_options(timeout=75000)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        out = args.screenshots or Path(tmp)
        out.mkdir(parents=True, exist_ok=True)
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        print("Chromium", browser.version, flush=True)
        try:
            exercise(browser, out)
            print("Stage recovery controls passed.")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
