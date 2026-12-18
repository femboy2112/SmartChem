"""Real Chromium checks of the isolated heat laboratory. Requires Playwright."""

import argparse
import hashlib
import shutil
import tempfile
from copy import deepcopy
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from . import core, thermal
from .server import LabServer


def _download(page):
    with page.expect_download() as download:
        page.locator("#download").click()
    raw = download.value.path().read_bytes()
    saved = core.decode(raw)
    pin = saved["verification"]["record_sha256"]
    assert core.encode(thermal.replay(saved, expected_sha256=pin)) == raw
    assert page.locator("#record-pin").text_content() == pin
    assert (
        page.locator("#source-pin").text_content()
        == saved["verification"]["source_sha256"]
    )
    return raw


def _import(page, payload, *, refused=False):
    page.locator("#file").set_input_files(
        {
            "name": "heat.json",
            "mimeType": "application/json",
            "buffer": payload,
        }
    )
    expect(page.locator("#upload")).to_be_enabled()
    if refused:
        expect(page.locator("#failure")).to_be_visible()
    else:
        expect(page.locator("#notice")).to_contain_text("Verified")


def _width(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator("#viewport").evaluate("el => el.scrollWidth <= el.clientWidth")


def _visit(browser, base, width, errors):
    page = browser.new_page(viewport={"width": width, "height": 920})
    page.set_default_timeout(75000)
    page.on("pageerror", lambda ex: errors.append(str(ex)))

    def monitor(request):
        if (
            not request.url.startswith(base + "/")
            or request.method == "POST"
            and (
                request.headers.get("x-vitriol") != "1"
                or not request.url.startswith(base + "/api/thermal-")
            )
        ):
            errors.append(request.url)

    page.on("request", monitor)
    page.goto(base + "/heat")
    page.wait_for_selector("#audit:not([hidden]), #failure:not([hidden])")
    assert page.locator("#failure").is_hidden(), page.locator("#failure").text_content()
    expect(page.locator("#scope")).to_contain_text("No chemical coupling")
    expect(page.locator("#evidence")).to_contain_text("UNVERIFIED")
    expect(page.locator('nav a[href="/field"]')).to_be_visible()
    _width(page)
    return page


def _compose(page):
    loc = page.locator
    loc("#settings summary").click()
    for token in ("8", "3.000000000000000001", "1e-999"):
        loc("#nx").fill(token)
        loc("#ny").fill("8")
        loc("#new-grid").click()
        expect(loc("#failure")).to_contain_text("36")
        expect(loc("#audit")).to_be_visible()
    loc("#nx").fill("3")
    loc("#ny").fill("2")
    loc("#new-grid").click()
    expect(loc("#download")).to_be_disabled()
    expect(loc("#audit")).to_be_hidden()
    expect(loc("#timeline")).to_be_hidden()
    for selector, token, valid in [
        ("#capacity", "3.00000000000000001", "3.0000"),
        ("#conductance", "1e-999", "5e-1"),
        ("#dt", "0.2500000000000000001", ".25"),
        ("#steps", "4.000000000000000001", "4"),
        ("#start", "298.150000000000000001", "298.15"),
    ]:
        loc(selector).fill(token)
        assert not loc(selector).evaluate("el => el.checkValidity()")
        loc("#run").click()
        expect(loc("#failure")).to_contain_text("decimal")
        expect(loc("#download")).to_be_disabled()
        loc(selector).fill(valid)
        assert loc(selector).evaluate("el => el.checkValidity()")
    loc("#cell-4").press("Enter")
    expect(loc("#cell-4")).to_be_focused()
    loc("#start").fill("310.15")
    loc("#edge").select_option("0,1")
    loc("#barrier").select_option("wall")
    loc("#edge").select_option("1,4")
    loc("#barrier").select_option("valve")
    loc("#add-bath").click()
    loc("#baths select").select_option("1,N")
    loc("#baths input").first.fill("284.150000000000000001")
    loc("#run").click()
    expect(loc("#failure")).to_contain_text("decimal")
    loc("#baths input").first.fill("284.15")
    loc("#baths input").last.fill(".6")
    loc("#add-stage").click()
    loc("#valves input").check()
    loc("#steps").fill("2")
    loc("#add-bath").click()
    loc("#baths select").select_option("3,W")
    loc("#baths input").first.fill("316.15")
    loc("#settings summary").click()
    loc("#run").click()
    expect(loc("#download")).to_be_enabled()
    raw = _download(page)
    s = core.decode(raw)["spec"]
    assert (s["nx"], s["ny"], s["dt_s"], s["capacity_J_K"], s["conductance_W_K"]) == (
        3,
        2,
        0.25,
        3,
        0.5,
    )
    assert s["valves"] == [[1, 4]] and s["walls"] == [[0, 1]]
    assert s["initial_K"] == [298.15] * 4 + [310.15, 298.15]
    assert s["stages"] == [
        {
            "steps": 4,
            "open": [],
            "baths": [
                {
                    "cell": 1,
                    "side": "N",
                    "temperature_K": 284.15,
                    "conductance_W_K": 0.6,
                }
            ],
        },
        {
            "steps": 2,
            "open": [[1, 4]],
            "baths": [
                {
                    "cell": 3,
                    "side": "W",
                    "temperature_K": 316.15,
                    "conductance_W_K": 0.5,
                }
            ],
        },
    ]
    return raw


def _inspect(page, raw):
    loc = page.locator
    result = core.decode(raw)["result"]
    frames = result["frames"]
    loc("#cell-4").click()
    loc("#channel").select_option("face:1,4")
    for i, frame in enumerate(frames):
        if i:
            loc("#next").click()
        assert int(loc("#frame").input_value()) == i
        expect(loc("#event")).to_contain_text(frame["side"])
        assert (
            float(loc("#reading").get_attribute("title")) == frame["temperature_K"][4]
        )
        flow = next(x for x in frame["faces"] if (x["tail"], x["head"]) == (1, 4))
        assert float(loc("#power").get_attribute("title")) == flow["power_W"]
        assert float(loc("#transfer").get_attribute("title")) == flow["transfer_J"]
        assert (
            float(loc("#temperatures circle").nth(i).get_attribute("data-value"))
            == frame["temperature_K"][4]
        )
        assert (
            float(loc("#heats circle").nth(i).get_attribute("data-value"))
            == flow["transfer_J"]
        )
        if i == 4:
            assert flow["state"] == "VALVE_CLOSED" and flow["power_W"] == 0
        if i == 5:
            assert flow["state"] == "VALVE_OPEN" and flow["power_W"] < 0
            assert (
                flow["transfer_J"] == 0 and frame["time_s"] == frames[i - 1]["time_s"]
            )
    assert float(loc("#transfer").get_attribute("title")) < 0
    for i, balance in enumerate(result["ledgers"]):
        row = loc("#balances tr").nth(i).locator("td")
        for j, key in enumerate(
            ["change_J", "external_J", "residual_J", "tolerance_J"], start=1
        ):
            assert float(row.nth(j).get_attribute("title")) == balance[key]
    loc("#channel").select_option("bath:1,N")
    expect(loc("#transfer")).to_have_text("—")
    expect(loc("#heats circle")).to_have_count(5)
    loc('#temperatures [data-index="1"]').click()
    assert (
        float(loc("#transfer").get_attribute("title"))
        == frames[1]["baths"][0]["transfer_J"]
        < 0
    )
    loc("#channel").select_option("net")
    assert float(loc("#transfer").get_attribute("title")) == frames[1]["external_J"]
    loc("#channel").select_option("face:1,4")
    loc("#frame").press("End")
    assert int(loc("#frame").input_value()) == len(frames) - 1


def _hostile(page, raw):
    data = core.decode(raw)
    mutant = deepcopy(data)
    mutant["result"]["frames"][-1]["baths"][0]["transfer_J"] *= -1
    del mutant["verification"]["record_sha256"]
    mutant["verification"]["record_sha256"] = hashlib.sha256(
        core.encode(mutant)
    ).hexdigest()
    for forged in [
        core.encode(mutant),
        raw.replace(b'"dt_s":0.25', b'"dt_s":0.2500000000000000001'),
        raw.replace(b'"dt_s":0.25', b'"dt_s":1e-999'),
        raw.replace(b'"spec":', b'"spec":{},"spec":'),
        b'{"spec":{"callback":"<img src=x onerror=alert(1)>"}}',
        b"!" * ((1 << 20) + 1),
    ]:
        assert forged != raw
        _import(page, forged, refused=True)
        expect(page.locator("#download")).to_be_enabled()
        assert (
            page.locator("#record-pin").text_content()
            == data["verification"]["record_sha256"]
        )
    assert _download(page) == raw


def exercise(browser, base, out):
    errors = []
    page = _visit(browser, base, 1440, errors)
    page.screenshot(path=out / "thermal-example.png", full_page=True)
    original = _download(page)
    page.locator("#replay").click()
    expect(page.locator("#notice")).to_contain_text("Verified")
    assert _download(page) == original
    # Cancel a client request synchronously. No claim about interrupted CPU work.
    page.evaluate("""() => {
        document.getElementById('replay').click();
        document.getElementById('cancel').click();
    }""")
    expect(page.locator("#notice")).to_contain_text("Cancelled")
    assert _download(page) == original
    custom = _compose(page)
    _inspect(page, custom)
    page.screenshot(path=out / "thermal-switch.png", full_page=True)
    page.locator("#start").fill("300")
    expect(page.locator("#audit")).to_be_hidden()
    page.locator("#restore").click()
    assert _download(page) == custom
    _hostile(page, custom)
    mobile = _visit(browser, base, 390, errors)
    _import(mobile, custom)
    _inspect(mobile, custom)
    _width(mobile)
    assert _download(mobile) == custom
    mobile.screenshot(path=out / "thermal-mobile.png", full_page=True)
    assert not errors, errors
    for label, raw in [("example", original), ("custom", custom)]:
        print(
            label, len(raw), "bytes", core.decode(raw)["verification"]["record_sha256"]
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    expect.set_options(timeout=75000)
    with (
        tempfile.TemporaryDirectory() as tmp,
        LabServer(0) as server,
        sync_playwright() as pw,
    ):
        out = args.screenshots or Path(tmp)
        out.mkdir(parents=True, exist_ok=True)
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        print("Chromium", browser.version, flush=True)
        try:
            exercise(browser, f"http://127.0.0.1:{server.server_port}", out)
            print("Thermal browser controls passed.")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
