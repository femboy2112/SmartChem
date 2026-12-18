"""Optional Chromium controls for the per-step channel inspector."""

import argparse
import shutil
import tempfile
from copy import deepcopy
from pathlib import Path
from threading import Thread
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from . import core, field, integrals
from .field_e2e import check_width, export, scrub, upload, visit
from .server import LabServer

ROUTE = "**/api/field-integrals"


def scene(*, single=False):
    s = field.example()
    s.update(
        nx=3,
        ny=2,
        scheme="monolithic",
        dt_s=0.25,
        reactive_cells=[1],
        initial_mol={
            "A": [0, 0.01, 0, 0, 0, 0],
            "B": [0.004, 0, 0, 0, 0, 0],
            "S": [0, 0, 0, 0, 0, 0.002],
        },
        walls=[[0, 3], [1, 4], [2, 5]],
        valves=[[0, 1]],
        inlet_mol_s=[0, 0, 0, 0, 0.0001, 0],
        outlet_L_s=[0, 0, 0.03, 0, 0, 0],
        stages=[{"steps": 1, "open": []}, {"steps": 2, "open": [[0, 1]]}],
    )
    if single:
        s.update(
            nx=1,
            ny=1,
            initial_mol={"A": [0.002], "B": [0], "S": [0]},
            reactive_cells=[0],
            walls=[],
            valves=[],
            inlet_mol_s=[0],
            outlet_L_s=[0],
            stages=[{"steps": 1, "open": []}],
        )
    return field.run(s)


def download(page):
    with page.expect_download() as event:
        page.locator("#integral-download").click()
    return event.value.path().read_bytes()


def solve(page, record, expected):
    loc = page.locator
    with page.expect_response(ROUTE) as event:
        loc("#integral-check").click()
    response = event.value
    assert response.request.post_data_buffer == core.encode(record)
    assert response.ok, response.text()
    expect(loc("#integral-status")).to_contain_text("ENCLOSED")
    expect(loc("#integral-download")).to_have_text("Export intervals")
    assert response.body() == download(page) == core.encode(expected)
    assert loc("#integral-receipt").text_content() == response.text()
    print(
        "Real solve",
        expected["certificate_sha256"],
        len(response.body()),
        "bytes",
        flush=True,
    )


def inject(page, receipt, error):
    loc = page.locator
    page.route(
        ROUTE,
        lambda r: r.fulfill(content_type="application/json", body=core.encode(receipt)),
        times=1,
    )
    loc("#integral-check").click()
    expect(loc("#integral-check")).to_be_enabled()
    if error:
        expect(loc("#failure")).to_contain_text(error)
        expect(loc("#integral-download")).to_be_hidden()
        expect(loc("#integral-report")).to_be_hidden()
    else:
        expect(loc("#integral-status")).to_contain_text("INCOMPLETE_REFERENCE")
        expect(loc("#integral-selection")).to_be_hidden()
        expect(loc("#integral-download")).to_have_text("Export receipt")
        assert download(page) == core.encode(receipt)
    expect(loc("#integral-values tr")).to_have_count(0)


def controls(page, record, cert, sibling):
    loc = page.locator
    raw = core.encode(record)
    with page.expect_request(ROUTE):
        loc("#integral-check").click()
    loc("#integral-cancel").click()
    expect(loc("#notice")).to_contain_text("Cancelled")
    expect(loc("#integral-download")).to_be_hidden()
    inject(page, integrals.certificate(sibling["spec"], sibling), "do not match")
    altered = deepcopy(cert)
    altered["steps"][0]["cells_mol"][0]["in_A"] = [0.0, 1.0]
    inject(page, altered, "digest mismatch")
    for mutation in ("flipped", "swapped", "truncated", "half", "zero", "exit"):
        altered = deepcopy(cert)
        steps = altered["steps"]
        if mutation == "flipped":
            steps[-1]["faces_mol"][0]["A"].reverse()
        elif mutation == "swapped":
            steps[1]["cells_mol"].reverse()
        elif mutation == "truncated":
            steps.pop()
        elif mutation == "half":
            altered.update(status="INCOMPLETE_REFERENCE", reason="synthetic")
        elif mutation == "zero":
            steps[0]["faces_mol"][0]["A"] = [-0.1, 0.1]
        else:
            steps[1]["cells_mol"][2]["out_A"] = [0.0, 0.2]
        del altered["certificate_sha256"]
        altered["certificate_sha256"] = core._sha(core.encode(altered))
        inject(page, altered, "Invalid step")
    # Deliberately shrink the independent reference budget for this
    # response only. Do not override the server or the input grammar.
    with patch.object(integrals.fb, "_LIMIT", 1):
        incomplete = integrals.certificate(record["spec"], record)
    assert incomplete["status"] == "INCOMPLETE_REFERENCE" and not incomplete["steps"]
    inject(page, incomplete, None)
    assert export(page) == raw
    print(
        "Cancellation, stale response, corrupt digest, six rehashed mutations, incomplete result passed.",
        flush=True,
    )


def row(page, n, channel, direction, expected):
    values = (
        page.locator("#integral-values tr").nth(n).locator("td").all_text_contents()
    )
    assert values[:2] == [channel, direction], values
    assert list(map(float, values[2:])) == expected, (values, expected)


def inspect(page, record, cert, width, out):
    loc = page.locator
    loc("#edge-0-1").click()
    expect(loc("#integral-target")).to_have_value("0-1")
    scrub(page, 1)
    expect(loc("#integral-frame")).to_have_value("1")
    expect(loc("#integral-position")).to_contain_text("VALVE_CLOSED")
    row(page, 0, "Net A", "Zero", [0.0, 0.0])
    scrub(page, 2)
    expect(loc("#integral-position")).to_contain_text("No step ends")
    expect(loc("#integral-values tr")).to_have_count(0)
    assert (
        record["result"]["frames"][1]["time_s"]
        == record["result"]["frames"][2]["time_s"]
    )
    loc("#integral-frame").select_option("3")
    expect(loc("#frame")).to_have_value("3")
    expect(loc("#integral-position")).to_contain_text("VALVE_OPEN")
    face = cert["steps"][1]["faces_mol"][0]
    assert face["A"][1] < 0 < face["B"][0]
    row(page, 0, "Net A", "1 → 0", face["A"])
    row(page, 1, "Net B", "0 → 1", face["B"])
    check_width(page)
    loc("#integral").screenshot(path=out / f"face-{width}.png")
    loc("#integral-target").select_option("0-3")
    expect(loc("#face-data")).to_contain_text("WALL")
    row(page, 0, "Net A", "Zero", [0.0, 0.0])
    loc("#integral-target").select_option("3-4")
    neutral = next(e for e in cert["steps"][1]["faces_mol"] if e["tail"] == 3)
    assert neutral["B"][0] < 0 < neutral["B"][1]
    row(page, 1, "Net B", "Includes zero", neutral["B"])
    cells = cert["steps"][1]["cells_mol"]
    loc("#cell-1").click()
    expect(loc("#integral-target")).to_have_value("1")
    row(page, 0, "A → B", "As named", cells[1]["A_to_B"])
    row(page, 1, "B → A", "As named", cells[1]["B_to_A"])
    row(page, 2, "S → A", "Includes zero", cells[1]["S_to_A"])
    for n, target, channel, direction, key in [
        (2, 5, "S → A", "As named", "S_to_A"),
        (3, 4, "A source", "Into cell", "in_A"),
        (4, 2, "A exit", "Out of cell", "out_A"),
    ]:
        loc("#integral-target").select_option(str(target))
        expect(loc("#inspecting")).to_have_text(f"Cell {target}")
        row(page, n, channel, direction, cells[target][key])
    check_width(page)
    assert loc("#integral-step .scroll").evaluate(
        "s => s.scrollWidth <= s.clientWidth"
    ), width
    loc("#integral").screenshot(path=out / f"cell-{width}.png")
    assert export(page) == core.encode(record)
    print(
        width,
        "px · event sides, wall, valve, two directions, zero, unsigned and five channels passed.",
        flush=True,
    )


def exercise(browser, url, out):
    errors = []
    record, single = scene(), scene(single=True)
    cert = integrals.certificate(record["spec"], record)
    raw = core.encode(record)
    page = visit(browser, url, 1390, errors)
    loc = page.locator
    upload(page, raw)
    assert export(page) == raw
    controls(page, record, cert, single)
    solve(page, record, cert)
    inspect(page, record, cert, 1390, out)
    for width in (320, 671, 801, 880, 1000, 1101, 1390):
        page.set_viewport_size({"width": width, "height": 900})
        check_width(page, grid=False)
        sizes = loc("#integral-step .scroll").evaluate(
            "s => [s.scrollWidth, s.clientWidth]"
        )
        print("Viewport", width, "table and available widths", sizes, flush=True)
        assert sizes[0] <= sizes[1], (width, sizes)
    loc("#transfer-check").click()
    expect(loc("#failure")).to_contain_text("no separate native subflow")
    expect(loc("#transfer-report")).to_be_hidden()
    assert download(page) == core.encode(cert)
    loc("#fork").click()
    expect(loc("#integral")).to_be_hidden()
    upload(page, core.encode(single))
    expect(loc("#integral-report")).to_be_hidden()
    solve(page, single, integrals.certificate(single["spec"], single))
    expect(loc("#integral-target option")).to_have_count(1)
    expect(loc("#integral-values tr")).to_have_count(5)
    upload(page, raw)
    expect(loc("#integral-report")).to_be_hidden()
    expect(loc("#integral-download")).to_be_hidden()
    phone = visit(browser, url, 390, errors)
    upload(phone, raw)
    solve(phone, record, cert)
    inspect(phone, record, cert, 390, out)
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
        out.mkdir(exist_ok=True, parents=True)
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        print("Chromium", browser.version, flush=True)
        try:
            exercise(browser, f"http://127.0.0.1:{server.server_port}", out)
            print("Step amount inspector passed.")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
