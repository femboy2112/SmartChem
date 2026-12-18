"""Optional Chromium check of the signed transport inspector and raw export."""

import argparse
import shutil
import tempfile
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from . import core, transfers
from .field_e2e import check_width, compose, export, run, scrub, upload, visit
from .server import LabServer

ROUTE = "**/api/field-transfers"


def reconstruct(page, record):
    loc = page.locator
    with page.expect_response(ROUTE) as response:
        loc("#transfer-check").click()
    assert response.value.request.post_data_buffer == core.encode(record)
    assert response.value.ok, response.value.text()
    expect(loc("#transfer-report")).to_be_visible()
    with page.expect_download() as download:
        loc("#transfer-download").click()
    raw = download.value.path().read_bytes()
    assert raw == response.value.body()
    history = transfers.history(record["spec"], record)
    assert raw == core.encode(history)
    print(history["scheme"], history["history_sha256"], len(raw), "bytes", flush=True)
    return history


def cell_number(row, position):
    return float(row.locator("td").nth(position).get_attribute("title"))


def inspect(page, record, history, out, width):
    loc = page.locator
    loc("#edge-0-1").click()
    loc("#transfer-step summary").click()
    for i in [0, 4, 5, 6, 8]:
        scrub(page, i)
        frame = record["result"]["frames"][i]
        expect(loc("#transfer-position")).to_contain_text(f"Frame {i}")
        expect(loc("#face-data")).to_contain_text("A (mol/s)")
        expect(loc("#face-data")).to_contain_text("Unsplit reference")
        expect(loc("#face-data")).to_contain_text(f"Full stage {frame['stage'] + 1}")
        ref = record["result"]["ledgers"][frame["stage"]]["reference_integrals"]
        stage_amount = ref["faces"][0]["transfer_mol"]["A"]
        stage_display = loc("#face-data code").last.get_attribute("title")
        assert float(stage_display.split()[1]) == stage_amount
        flux = frame["faces"][0]["flux_mol_s"]["A"]
        assert float(loc("#face-data dd").nth(1).get_attribute("title")) == flux
        if frame["side"] == "START":
            expect(loc("#face-step")).to_contain_text("No transport step")
            expect(loc("#transfer-step")).to_be_hidden()
            expect(loc("#transfer-faces tr")).to_have_count(0)
            expect(loc("#transfer-ports tr")).to_have_count(0)
            if i == 5:
                assert flux < 0
            continue
        step = history["steps"][frame["step"] - 1]
        row = loc("#transfer-faces tr.selected")
        face = step["faces"][0]
        assert (face["tail"], face["head"]) == (0, 1)
        expect(row).to_contain_text("0 → 1")
        expect(row).to_contain_text(face["state"])
        expect(loc("#face-step")).to_contain_text(
            f"Step {step['step']} net transfer (mol)"
        )
        for j, key in enumerate(("A", "B")):
            assert cell_number(row, 2 + j) == face["transfer_mol"][key]
            assert cell_number(row, 4 + j) == face["dense_estimate_mol"][key]
        signed = face["transfer_mol"]["A"]
        assert signed == 0 if i == 4 else signed < 0
        assert (
            float(loc("#face-step + code").get_attribute("title").split()[1]) == signed
        )
        assert len(step["ports"]) == 2
        for j, port in enumerate(step["ports"]):
            row = loc("#transfer-ports tr").nth(j)
            expect(row).to_contain_text(
                "sink" if port["mode"] == "fixed_activity" else port["mode"]
            )
            assert cell_number(row, 2) == port["transfer_mol"]
            assert cell_number(row, 3) == port["dense_estimate_mol"]
            assert (
                cell_number(row, 2) > 0
                if port["cell"] == 4
                else cell_number(row, 2) < 0
            )
        check_width(page)
        assert loc("#transfer-step .scroll").evaluate_all(
            "nodes => nodes.every(s => s.scrollWidth <= s.clientWidth)"
        )
        if i == 6:
            loc("#transfer").screenshot(path=out / f"transfers-{width}.png")
            loc("#probe").screenshot(path=out / f"inspector-{width}.png")


def exercise(browser, url, out):
    errors = []
    page = visit(browser, url, 1390, errors)
    loc = page.locator
    example = core.decode(export(page))
    record = compose(page, out)
    raw = core.encode(record)
    with page.expect_request(ROUTE):
        loc("#transfer-check").click()
    loc("#transfer-cancel").click()
    expect(loc("#notice")).to_contain_text("Cancelled")
    expect(loc("#transfer-report")).to_be_hidden()
    assert export(page) == raw

    # Route one real history for a different run through this control only.
    prior = transfers.history(example["spec"], example)
    page.route(
        ROUTE,
        lambda r: r.fulfill(content_type="application/json", body=core.encode(prior)),
        times=1,
    )
    loc("#transfer-check").click()
    expect(loc("#failure")).to_contain_text("does not match")
    expect(loc("#transfer-report")).to_be_hidden()
    expect(loc("#transfer-download")).to_be_hidden()
    assert export(page) == raw
    history = reconstruct(page, record)
    inspect(page, record, history, out, 1390)
    loc("#fork").click()
    expect(loc("#transfer")).to_be_hidden()
    loc("#scheme").select_option("monolithic")
    simultaneous = run(page)
    expect(loc("#transfer-report")).to_be_hidden()
    loc("#transfer-check").click()
    expect(loc("#failure")).to_contain_text("no separate native subflow")
    expect(loc("#transfer-download")).to_be_hidden()
    assert export(page) == core.encode(simultaneous)
    loc("#rates-title").click()
    for rate in ["kf", "kr", "kd"]:
        loc("#" + rate).fill("0")
    transport = run(page)
    assert reconstruct(page, transport)["scheme"] == "monolithic"
    upload(page, raw)
    expect(loc("#transfer-report")).to_be_hidden()
    expect(loc("#transfer-download")).to_be_hidden()
    loc("#examples").click()
    loc("#sample-aqueous").click()
    expect(loc("#model")).to_have_value("acetate-ideal")
    run(page)
    expect(loc("#transfer")).to_be_hidden()

    mobile = visit(browser, url, 390, errors)
    upload(mobile, raw)
    assert reconstruct(mobile, record) == history
    inspect(mobile, record, history, out, 390)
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
            print("Signed transfer inspector passed.")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
