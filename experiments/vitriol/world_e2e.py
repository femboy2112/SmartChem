"""Local composer, world admission and exact viewer transfer using Chromium."""

import argparse
import hashlib
import shutil
import tempfile
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from . import core, world
from .server import Handler, LabServer


class ObserveUpload(Handler):
    """File request bodies may be absent from Chromium's request metadata."""

    def _job(self, operation, data=b""):
        if operation == "world-replay":
            self.server.last_upload = data
        return super()._job(operation, data)


def width(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def export(page):
    with page.expect_download() as saved:
        page.locator("#export").click()
    return saved.value.path().read_bytes()


def upload(page, data):
    page.locator("#file").set_input_files(
        {"name": "world.json", "mimeType": "application/json", "buffer": data}
    )
    expect(page.locator("#check")).to_be_enabled()


def visit(browser, url, pixels, errors):
    page = browser.new_page(
        viewport={"width": pixels, "height": 844 if pixels < 500 else 980}
    )
    page.set_default_timeout(75000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: errors.append(r.url) if not r.url.startswith(url + "/") else None,
    )
    page.goto(url + "/create")
    expect(page.locator("#check")).to_be_enabled()
    width(page)
    return page


def check(page, *, allowed=True):
    loc = page.locator
    with page.expect_response("**/api/world-check") as response:
        loc("#check").click()
    report = response.value.json()
    assert report["status"] == ("ADMITTED" if allowed else "REFUSED"), report
    expect(loc("#status")).to_have_text(report["status"])
    for d in report["decisions"]:
        expect(loc("#decisions")).to_contain_text(d["detail"])
    assert loc("#run").is_enabled() == allowed
    return response.value.request.post_data_buffer


def solve(page, raw):
    loc = page.locator
    with page.expect_response("**/api/world-run") as response:
        loc("#run").click()
    assert response.value.request.post_data_buffer == raw
    expect(loc("#check")).to_be_enabled()
    assert loc("#failure").is_hidden(), loc("#failure").inner_text()
    saved = export(page)
    assert saved == response.value.body()
    record = core.decode(saved)
    pin = record["verification"]["record_sha256"]
    assert core.encode(world.replay(record, expected_sha256=pin)) == saved
    expect(loc("#digest")).to_have_text(pin)
    expect(loc("#claim")).to_contain_text("UNVERIFIED")
    assert record["verification"]["uncertainty"] == "UNKNOWN"
    print(record["world"]["family"], pin, len(saved), "bytes", flush=True)
    return saved


def field_case(page, out):
    loc = page.locator
    for key, item in world.catalog()["families"].items():
        loc("#family").select_option(key)
        assert (
            loc("#model option").evaluate_all("o => o.map(e => e.value)")
            == item["models"]
        )
    loc("#family").select_option("exchange")
    loc("#mode-0").select_option("membrane")
    loc("#vent-0").select_option("true")
    loc("#add-stage").click()
    loc("#mode-1").select_option("closed")
    loc("#vent-1").select_option("false")
    schedule = core.decode(check(page))["schedule"]
    assert [(s["transport_mode"], s["vented"]) for s in schedule] == [
        ("membrane", True),
        ("closed", False),
    ]
    loc("#family").select_option("calcite")
    loc("#clear").click()
    expect(loc("#stocks article")).to_have_count(3)
    expect(loc("#amount-0")).to_be_disabled()
    check(page, allowed=False)
    expect(loc("#decisions")).to_contain_text("missing")
    loc("#family").select_option("tracer")
    loc("#stages input[type=checkbox]").last.uncheck()
    assert core.decode(check(page))["schedule"][-1]["open"] == []
    loc("#family").select_option("acetate")
    loc("#geometry summary").first.click()
    loc("#nx").fill("3.000000000000000001")
    loc("#build").click()
    expect(loc("#failure")).to_contain_text("36")
    loc("#nx").fill("3")
    loc("#ny").fill("1")
    loc("#build").click()
    expect(loc("#stocks article")).to_have_count(0)
    loc("#model").select_option("acetate-davies")
    loc("#dt").fill("0.25")
    loc("#volume").fill("0.8")
    loc("#ga").fill("0.14")
    loc("#add-stock").click()
    loc("#material-0").select_option("acid")
    for token in [
        "0.10000000000000001",
        "100000.000000000001",
        "1e-999",
        "1." + "0" * 60 + "1",
    ]:
        loc("#amount-0").fill(token)
        assert not loc("#amount-0").evaluate("e => e.checkValidity()")
    loc("#amount-0").fill("9")
    loc("#add-stock").click()
    loc("#material-1").select_option("acid")
    loc("#amount-1").fill("3500")
    loc("#unit-1").select_option("umol")
    check(page, allowed=False)
    expect(loc("#decisions")).to_contain_text("duplicate")
    page.screenshot(path=out / "refusal.png", full_page=True)
    loc("#material-1").select_option("bicarbonate")
    loc("#at-1").select_option("2")
    loc("#add-stage").click()
    loc("#steps-1").fill("3")
    raw = check(page)
    assert core.decode(raw)["inventory"] == [
        {"material": "acid", "amount": 9, "unit": "mmol", "at": 0},
        {"material": "bicarbonate", "amount": 3500, "unit": "umol", "at": 2},
    ]
    saved = solve(page, raw)
    record = core.decode(saved)
    native = record["record"]["spec"]
    assert native["initial_mol"] == {
        "A": [0.009, 0, 0],
        "B": [0, 0, 0.0035],
        "S": [0, 0, 0],
    }
    assert native["conductance_L_s"] == {"A": 0.14, "B": 0.14}
    assert native["stages"] == [{"steps": 4, "open": []}, {"steps": 3, "open": []}]
    assert native["model"] == "acetate-davies"
    assert (native["nx"], native["ny"], native["cell_volume_L"], native["dt_s"]) == (
        3,
        1,
        0.8,
        0.25,
    )
    width(page)
    page.screenshot(path=out / "world.png", full_page=True)
    loc("#save").click()
    with page.expect_request("**/api/world-run"):
        loc("#run").click()
    loc("#cancel").click()
    expect(loc("#notice")).to_contain_text("Cancelled")
    assert export(page) == saved
    loc("#amount-0").fill("8")
    expect(loc("#run")).to_be_disabled()
    loc("#book").click()
    with page.expect_response("**/api/world-replay") as response:
        loc("#saved button").first.click()
    assert response.value.ok
    expect(loc("#check")).to_be_enabled()
    expect(loc("#amount-0")).to_have_value("8")
    assert export(page) == saved
    return saved


def tamper(page, saved, server):
    loc = page.locator
    for key in ("child", "evidence"):
        bad = core.decode(saved)
        if key == "child":
            bad["record"]["result"]["frames"][0]["aqueous"]["pH_activity"][0] = 9
        else:
            bad["verification"]["empirical"] = "PASS"
        v = bad["verification"]
        del v["record_sha256"]
        v["record_sha256"] = hashlib.sha256(core.encode(bad)).hexdigest()
        with page.expect_response("**/api/world-replay") as response:
            upload(page, core.encode(bad))
        assert response.value.status == 422
        expect(loc("#failure")).to_be_visible()
        expect(loc("#amount-0")).to_have_value("8")
        assert export(page) == saved
    # Preserve the original token, even when Number(token) equals 9.
    overprecise = saved.replace(b'"amount":9,', b'"amount":9.000000000000000001,', 1)
    assert overprecise != saved
    with page.expect_response("**/api/world-replay") as response:
        upload(page, overprecise)
    meta = response.value.request.post_data_buffer
    print(
        "File import bytes at server / Chromium metadata",
        len(server.last_upload),
        len(meta) if meta is not None else "absent",
        flush=True,
    )
    assert response.value.status == 422
    assert server.last_upload == overprecise
    expect(loc("#failure")).to_contain_text("precision")
    upload(page, b'{"world":null,"world":null}')
    expect(loc("#failure")).to_contain_text("duplicate")
    upload(page, b" " * (core.LIMIT + 1))
    expect(loc("#failure")).to_contain_text("exceeds")
    assert export(page) == saved
    loc("#replay").click()
    expect(loc("#notice")).to_contain_text("Replayed")
    expect(loc("#amount-0")).to_have_value("8")


def open_native(page, saved, endpoint, ready):
    expected = core.encode(core.decode(saved)["record"])
    with (
        page.expect_response("**/api/world-open") as sent,
        page.expect_response("**/api/" + endpoint) as received,
    ):
        page.locator("#open").click()
    assert sent.value.request.post_data_buffer == saved
    assert received.value.request.post_data_buffer == expected
    expect(page.locator(ready)).to_be_visible()
    assert page.evaluate("sessionStorage.getItem('vitriol-world-open')") is None
    assert export(page) == expected
    width(page)


def field_transfer(browser, url, saved, errors, out):
    page = visit(browser, url, 390, errors)
    assert page.evaluate("localStorage.length") == 0
    upload(page, saved)
    assert export(page) == saved
    width(page)
    page.screenshot(path=out / "phone.png", full_page=True)
    open_native(page, saved, "field-replay", "#audit")
    page.screenshot(path=out / "spatial.png", full_page=True)
    page.goto(url + "/create")
    expect(page.locator("#check")).to_be_enabled()
    bad = core.decode(saved)["record"]
    bad["verification"]["empirical"] = "PASS"
    page.evaluate(
        "r => sessionStorage.setItem('vitriol-world-open',r)", core.encode(bad).decode()
    )
    with page.expect_response("**/api/field-replay") as response:
        page.goto(url + "/field#world")
    assert response.value.status == 422
    expect(page.locator("#failure")).to_be_visible()
    expect(page.locator("#audit")).to_be_hidden()
    assert page.evaluate("sessionStorage.getItem('vitriol-world-open')") is None
    page.close()


def exercise(browser, url, out, server):
    errors = []
    page = visit(browser, url, 1390, errors)
    saved = field_case(page, out)
    tamper(page, saved, server)
    field_transfer(browser, url, saved, errors, out)
    loc = page.locator
    loc("#family").select_option("calcite")
    loc("#clear").click()
    loc("#add-stock").click()
    loc("#amount-3").fill("8")
    loc("#duration-0").fill("120")
    loc("#steps-0").fill("6")
    calcite = solve(page, check(page))
    stock = core.decode(calcite)["record"]["spec"]["initial"]
    assert next(i for i in stock if i["species"] == "CaCO3(s)")["amount_mol"] == 0.008
    open_native(page, calcite, "replay", "#results")
    page.screenshot(path=out / "workbench.png", full_page=True)
    assert not errors, errors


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
        server.RequestHandlerClass = ObserveUpload
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        print("Chromium", browser.version, flush=True)
        try:
            exercise(browser, f"http://127.0.0.1:{server.server_port}", out, server)
            print("Composer browser controls passed.")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
