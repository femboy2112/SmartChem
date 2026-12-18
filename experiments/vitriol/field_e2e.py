"""Real Chromium qualification of the spatial workbench. Optional Playwright dependency."""

import argparse
import hashlib
import shutil
import tempfile
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from . import aqueous_certificate, core, field_bound, instrument
from .server import LabServer


def export(page):
    with page.expect_download() as download:
        page.locator("#export").click()
    raw = download.value.path().read_bytes()
    parsed = core.decode(raw)
    assert core.encode(parsed) == raw
    return raw


def checked(raw):
    """Separate Python entry point and pin. Numerical references live in the kernel tests."""
    record = core.decode(raw)
    receipt = record["verification"]
    fresh = instrument.replay(record, expected_sha256=receipt["record_sha256"])
    assert core.encode(fresh) == raw
    assert receipt["empirical"] == "UNVERIFIED" and receipt["uncertainty"] == "UNKNOWN"
    print(
        record["spec"]["model"], receipt["record_sha256"], len(raw), "bytes", flush=True
    )
    return record


def upload(page, data):
    page.locator("#file").set_input_files(
        {"name": "record.json", "mimeType": "application/json", "buffer": data}
    )
    expect(page.locator("#run")).to_be_enabled()


def run(page):
    loc = page.locator
    loc("#run").click()
    expect(loc("#run")).to_be_enabled()
    assert loc("#failure").is_hidden(), loc("#failure").inner_text()
    expect(loc("#audit")).to_be_visible()
    return checked(export(page))


def check_width(page, *, grid=True):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if grid:
        assert page.locator(".viewport").evaluate("e => e.scrollWidth <= e.clientWidth")


def visit(browser, url, width, errors):
    page = browser.new_page(
        viewport={"width": width, "height": 844 if width < 500 else 980}
    )
    page.set_default_timeout(75000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: errors.append(r.url) if not r.url.startswith(url + "/") else None,
    )
    page.goto(url + "/field")
    expect(page.locator("#audit")).to_be_visible()
    expect(page.locator("#scope-note")).to_contain_text("UNVERIFIED")
    check_width(page)
    return page


def compose(page, directory):
    loc = page.locator
    loc("#grid-size").click()
    loc("#nx").fill("8")
    loc("#ny").fill("8")
    loc("#clear-grid").click()
    expect(loc("#failure")).to_contain_text("36")
    loc("#nx").fill("3.000000000000000001")
    loc("#ny").fill("2")
    loc("#clear-grid").click()
    expect(loc(".cell")).to_have_count(12)
    assert not loc("#nx").evaluate("e => e.checkValidity()")
    loc("#nx").fill("3")
    loc("#clear-grid").click()
    expect(loc("#audit")).to_be_hidden()
    expect(loc(".cell")).to_have_count(6)
    loc("#volume").fill("0.8")
    loc("#dt").fill("0.250000000000000001")
    assert not loc("#dt").evaluate("e => e.checkValidity()")
    loc("#dt").fill("0.25")
    for token in ["0.0100000000000000001", "1e-999"]:
        loc("#amount").fill(token)
        loc("#cell-1").click()
        assert not loc("#amount").evaluate("e => e.checkValidity()")
        expect(loc("#cell-1")).to_have_attribute("title", "Cell 1 · A · aqueous 0 mol ")
    loc("#amount").fill("0.0100")
    loc("#cell-1").click()
    for ink, value, i in [
        ("B", ".004", 0),
        ("S", ".002", 5),
        ("inlet_mol_s", ".0001", 4),
        ("outlet_L_s", ".03", 2),
    ]:
        loc("#ink").select_option(ink)
        loc("#amount").fill(value)
        loc(f"#cell-{i}").click()
    loc("[data-tool=react]").click()
    loc("#cell-1").press("Enter")
    expect(loc("#cell-1")).to_be_focused()
    loc("[data-tool=wall]").click()
    loc("#edge-3-4").click()
    loc("[data-tool=valve]").click()
    loc("#edge-0-1").click()
    loc("#add").click()
    page.get_by_label("Stage 2 steps").fill("3")
    page.get_by_label("Stage 2 open valve 0–1").check()
    loc("[data-tool=inspect]").click()
    loc("#metric").select_option("A")
    loc("#edge-0-1").click()
    expect(loc("#face-data")).to_contain_text("VALVE_CLOSED")
    page.screenshot(path=directory / "draft.png", full_page=True)
    record = run(page)
    s = record["spec"]
    assert (s["nx"], s["ny"], s["cell_volume_L"], s["dt_s"]) == (3, 2, 0.8, 0.25)
    assert s["initial_mol"] == {
        "A": [0, 0.01, 0, 0, 0, 0],
        "B": [0.004, 0, 0, 0, 0, 0],
        "S": [0, 0, 0, 0, 0, 0.002],
    }
    assert s["inlet_mol_s"] == [0, 0, 0, 0, 0.0001, 0]
    assert s["outlet_L_s"] == [0, 0, 0.03, 0, 0, 0]
    assert s["reactive_cells"] == [1]
    assert s["valves"] == [[0, 1]] and s["walls"] == [[3, 4]]
    assert s["stages"] == [{"steps": 4, "open": []}, {"steps": 3, "open": [[0, 1]]}]
    return record


def scrub(page, index):
    page.locator("#frame").evaluate(
        """(el, i) => {el.value = i; el.dispatchEvent(new Event('input'))}""", index
    )


def inspect(page, record, directory):
    loc = page.locator
    frames = record["result"]["frames"]
    assert len(frames) == 9
    loc("#edge-0-1").click()
    for i, side, state in [(4, "END", "VALVE_CLOSED"), (5, "START", "VALVE_OPEN")]:
        scrub(page, i)
        f = frames[i]
        expect(loc("#event")).to_contain_text(side)
        expect(loc("#time")).to_have_text("1 s")
        expect(loc("#face-data")).to_contain_text("A (mol/s)")
        expect(loc("#face-data")).to_contain_text(state)
        expect(loc("#reading")).to_contain_text("mol/L")
        assert (
            float(loc("#reading").get_attribute("title"))
            == f["concentrations_mol_L"]["A"][0]
        )
        link = next(e for e in f["faces"] if (e["tail"], e["head"]) == (0, 1))
        actual = float(loc("#face-data dd").nth(1).get_attribute("title"))
        assert actual == link["flux_mol_s"]["A"]
        assert actual == 0 if i == 4 else actual < 0
    page.screenshot(path=directory / "switch.png", full_page=True)
    loc("#cell-5").click()
    loc("#metric").select_option("grains")
    assert float(loc("#reading").get_attribute("title")) == frames[5]["grains"][5]
    expect(loc("#cell-data code")).to_have_text(frames[5]["residual_mol"][5])
    scrub(page, 0)
    loc("#play").click()
    expect(loc("#frame")).not_to_have_value("0")
    loc("#play").click()
    expect(loc("#play")).to_have_text("Play")
    paused = loc("#frame").input_value()
    page.wait_for_timeout(750)
    assert loc("#frame").input_value() == paused
    i = int(paused)
    assert float(loc("#reading").get_attribute("title")) == frames[i]["grains"][5]


def check_bound(page, record, example, directory):
    """A bound is optional, tied to one record and indexed by sample side."""
    loc = page.locator
    route = "**/api/field-bound"
    with page.expect_request(route) as sent:
        loc("#bound-check").click()
    assert sent.value.post_data_buffer == core.encode(record)
    loc("#bound-cancel").click()
    expect(loc("#notice")).to_contain_text("Cancelled")
    expect(loc("#bound-report")).to_be_hidden()

    # Simulate a stale response with a real certificate for another run.
    other = field_bound.certificate(example["spec"], example)
    page.route(
        route,
        lambda r: r.fulfill(content_type="application/json", body=core.encode(other)),
        times=1,
    )
    loc("#bound-check").click()
    expect(loc("#failure")).to_contain_text("identity mismatch")
    expect(loc("#bound-report")).to_be_hidden()
    assert export(page) == core.encode(record)

    # Use the real kernel with a deliberately exhausted work limit for this
    # presentation control only. The live server keeps its production limits.
    from unittest.mock import patch

    with patch.object(field_bound, "_LIMIT", 1):
        incomplete = field_bound.certificate(record["spec"], record)
    assert incomplete["status"] == "INCOMPLETE_REFERENCE"
    page.route(
        route,
        lambda r: r.fulfill(
            content_type="application/json", body=core.encode(incomplete)
        ),
        times=1,
    )
    loc("#bound-check").click()
    expect(loc("#bound-status")).to_contain_text("No bound available")
    expect(loc("#sample-bound")).to_be_hidden()
    expect(loc("#bound-status")).not_to_contain_text("Maximum upper bound")

    with page.expect_response(route) as response:
        loc("#bound-check").click()
    assert response.value.ok
    expect(loc("#bound-status")).to_contain_text("ENCLOSED")
    with page.expect_download() as download:
        loc("#bound-download").click()
    raw = download.value.path().read_bytes()
    assert raw == response.value.body()
    certificate = field_bound.certificate(record["spec"], record)
    assert core.encode(certificate) == raw
    assert certificate["record_sha256"] == record["verification"]["record_sha256"]
    expect(loc("#bound-scope")).to_contain_text(certificate["scope"])
    value = loc("#bound-status").inner_text().split("bound ")[1].split()[0]
    assert float(value) == certificate["max_state_error_upper_mol"]
    for row in certificate["frames"]:
        scrub(page, row["index"])
        expect(loc("#event")).to_contain_text(row["side"])
        expect(loc("#sample-bound")).to_contain_text(f"Sample {row['index']} ·")
        assert (
            float(loc("#sample-bound").inner_text().split()[-2])
            == row["state_error_upper_mol"]
        )
        assert (
            loc("#sample-bound").get_attribute("title")
            == row["state_error_upper_exact_mol"] + " mol"
        )
    print("bound", certificate["certificate_sha256"], len(raw), "bytes", flush=True)
    page.screenshot(path=directory / "bound.png", full_page=True)
    assert export(page) == core.encode(record)
    loc("#draft").click()
    expect(loc("#bound")).to_be_hidden()
    loc("#record").click()
    expect(loc("#bound-report")).to_be_hidden()
    expect(loc("#sample-bound")).to_be_hidden()


def fork_and_restore(page, record):
    loc = page.locator
    scrub(page, 5)
    loc("#save").click()
    loc("#fork").click()
    loc("[data-tool=paint]").click()
    loc("#amount").fill(".015")
    loc("#cell-1").click()
    loc("#replay").click()
    expect(loc("#notice")).to_contain_text("Verified")
    expect(loc("#draft")).to_have_attribute("aria-pressed", "true")
    assert loc("#reading").get_attribute("title") == "0.015"
    with page.expect_request("**/api/field-run"):
        loc("#run").click()
    loc("#cancel").click()
    expect(loc("#notice")).to_contain_text("Cancelled")
    assert export(page) == core.encode(record)
    second = run(page)
    assert second["spec"]["initial_mol"]["A"][1] == 0.015
    expect(loc("#comparison")).to_be_visible()
    scrub(page, 5)
    original = record["result"]["frames"][5]["concentrations_mol_L"]["A"][1]
    latest = second["result"]["frames"][5]["concentrations_mol_L"]["A"][1]
    assert float(loc("#relative").inner_text().split()[1]) == float(f"{original:.7g}")
    assert float(loc("#reading").get_attribute("title")) == latest
    loc("#unpin").click()
    loc("#book").click()
    with page.expect_response("**/api/field-replay") as response:
        page.get_by_role("button", name="Compare", exact=True).click()
    assert response.value.ok
    expect(loc("#comparison")).to_be_visible()
    loc("#unpin").click()
    loc("#book").click()
    with page.expect_response("**/api/field-replay") as response:
        loc("#saved button").first.click()
    assert response.value.ok
    expect(loc("#frame")).to_have_value("5")
    assert export(page) == core.encode(record)
    return core.encode(second)


def hostile(page, raw, other):
    loc = page.locator
    for target in ("outcome", "topology", "model", "source"):
        bad = core.decode(raw)
        if target == "outcome":
            bad["result"]["frames"][0]["amounts_mol"]["A"][0] = 0.05
        elif target == "topology":
            bad["spec"]["walls"] = [[2, 3]]  # row wrap
        elif target == "model":
            bad["spec"]["model"] = "unknown"
        else:
            bad["verification"]["source_sha256"] = "0" * 64
        v = bad["verification"]
        del v["record_sha256"]
        v["record_sha256"] = hashlib.sha256(core.encode(bad)).hexdigest()
        with page.expect_response("**/api/field-replay") as response:
            upload(page, core.encode(bad))
        assert response.value.status == 422, response.value.status
        expect(loc("#failure")).to_be_visible()
        assert export(page) == raw
    upload(page, b'{"spec":null,"spec":null}')
    expect(loc("#failure")).to_contain_text("duplicate")
    upload(page, b" " * (core.LIMIT + 1))
    expect(loc("#failure")).to_contain_text("exceeds")
    assert export(page) == raw
    # Even another perfectly replayable record must not open under this key.
    page.evaluate(
        """raw => {const k = Object.keys(localStorage)[0];
                    localStorage.setItem(k,JSON.stringify({raw,index: 0}))}""",
        other.decode(),
    )
    loc("#book").click()
    loc("#saved button").first.click()
    expect(loc("#failure")).to_contain_text("identifier mismatch")
    assert export(page) == raw


def acidity_check(page, record, directory, stale=None):
    """A pH claim belongs to one record, sample, cell and convention."""
    from unittest.mock import patch

    loc = page.locator
    endpoint = "**/api/field-acidity"
    if stale is None:
        with page.expect_request(endpoint):
            loc("#acidity-check").click()
        loc("#acidity-cancel").click()
        expect(loc("#notice")).to_contain_text("Cancelled")
        expect(loc("#acidity-report")).to_be_hidden()
        # An exhausted transport proof may still permit conditional bounds.
        # Force this budget only in the local diagnostic fixture.
        with patch.object(field_bound, "_LIMIT", 1):
            partial = aqueous_certificate.certificate(record["spec"], record)
        assert partial["conditional"]["status"] == "ENCLOSED"
        assert partial["propagated"]["status"] == "INCOMPLETE_REFERENCE"
        page.route(
            endpoint,
            lambda r: r.fulfill(
                content_type="application/json", body=core.encode(partial)
            ),
            times=1,
        )
        loc("#acidity-check").click()
        expect(loc("#conditional")).to_contain_text("ENCLOSED")
        expect(loc("#propagated")).to_contain_text("No bound")
        expect(loc("#propagated")).not_to_contain_text("Run maximum")
    else:
        page.route(
            endpoint,
            lambda r: r.fulfill(content_type="application/json", body=stale),
            times=1,
        )
        loc("#acidity-check").click()
        expect(loc("#failure")).to_contain_text("identity mismatch")
        expect(loc("#acidity-report")).to_be_hidden()
    with page.expect_response(endpoint) as response:
        loc("#acidity-check").click()
    assert response.value.ok
    assert response.value.request.post_data_buffer == core.encode(record)
    expect(loc("#acidity-report")).to_be_visible()
    with page.expect_download() as saved:
        loc("#acidity-download").click()
    raw = saved.value.path().read_bytes()
    certificate = aqueous_certificate.certificate(record["spec"], record)
    assert raw == response.value.body() == core.encode(certificate)
    assert certificate["record_sha256"] == record["verification"]["record_sha256"]
    expect(loc("#acidity-scope")).to_contain_text(certificate["scope"])
    for index, cell in [(4, 1), (5, 6), (len(record["result"]["frames"]) - 1, 6)]:
        scrub(page, index)
        loc(f"#cell-{cell}").click()
        f = record["result"]["frames"][index]
        expect(loc("#acidity-position")).to_contain_text(
            f"Cell {cell} · Sample {index}"
        )
        expect(loc("#acidity-position")).to_contain_text(f["side"])
        for key in ("conditional", "propagated"):
            lane = certificate[key]
            assert lane["status"] == "ENCLOSED", lane["reason"]
            entry = lane["frames"][index]
            card = loc("#" + key + " p")
            assert float(card.nth(1).inner_text().split()[-1]) == lane["max_error_pH"]
            assert (
                float(card.nth(2).inner_text().split()[-1])
                == entry["activity_error_pH"][cell]
            )
            assert (
                float(card.nth(3).inner_text().split()[-1])
                == entry["concentration_error_pH"][cell]
            )
    assert export(page) == core.encode(record)
    print("acidity", certificate["certificate_sha256"], len(raw), "bytes", flush=True)
    page.screenshot(
        path=directory / (record["spec"]["model"] + "-pH.png"), full_page=True
    )
    return raw


def liquid_brush(page):
    """Paint exact decimal endpoints on both sides of a rounded product."""
    loc = page.locator
    loc("#examples").click()
    loc("#sample-aqueous").click()
    expect(loc("#model")).to_have_value("acetate-ideal")
    loc("[data-tool=paint]").click()
    for volume, allowed, excess in [
        ("0.142", "0.00355", "0.0035500000000000006"),
        ("0.1", "0.0025", "0.0025000000000000005"),
    ]:
        loc("#volume").fill(volume)
        loc("#amount").fill(allowed)
        loc("#cell-0").click()
        assert loc("#amount").evaluate("e => e.checkValidity()")
        expect(loc("#reading")).to_have_attribute("title", allowed)
        loc("#amount").fill(excess)
        loc("#cell-0").click()
        assert not loc("#amount").evaluate("e => e.checkValidity()")
        expect(loc("#reading")).to_have_attribute("title", allowed)
    print("Liquid brush endpoints passed", flush=True)


def aqueous(page, directory):
    loc = page.locator
    loc("#examples").click()
    loc("#sample-aqueous").click()
    expect(loc("#model")).to_have_value("acetate-ideal")
    expect(loc("[data-tool=react]")).to_be_hidden()
    loc("[data-tool=paint]").click()
    assert loc("#ink option").count() == 2
    loc("#amount").fill(".012")
    loc("#cell-0").click()
    ideal = run(page)
    expect(loc("#bound")).to_be_hidden()
    assert ideal["spec"]["initial_mol"]["A"][0] == 0.012
    prior = acidity_check(page, ideal, directory)
    loc("#fork").click()
    expect(loc("#acidity-report")).to_be_hidden()
    loc("#model").select_option("acetate-davies")
    davies = run(page)
    expect(loc("#bound-check")).to_be_hidden()
    assert davies["spec"] == {**ideal["spec"], "model": "acetate-davies"}
    acidity_check(page, davies, directory, prior)
    sweep(page, davies, "pH", lambda f: f["aqueous"]["pH_activity"])
    loc("#cell-6").click()
    loc("#metric").select_option("pH")
    x = davies["result"]["frames"][-1]["aqueous"]
    y = ideal["result"]["frames"][-1]["aqueous"]
    assert float(loc("#reading").get_attribute("title")) == x["pH_activity"][6]
    assert float(loc("#relative").inner_text().split()[1]) == float(
        f"{y['pH_activity'][6]:.7g}"
    )
    assert x["pH_activity"][6] != y["pH_activity"][6]
    expect(loc("#chemistry dd")).to_have_count(8)
    expect(loc("#history circle.reference")).to_have_count(
        len(ideal["result"]["frames"])
    )
    check_width(page)
    page.screenshot(path=directory / "davies.png", full_page=True)
    page.set_viewport_size({"width": 390, "height": 844})
    check_width(page)
    page.screenshot(path=directory / "davies-phone.png", full_page=True)
    for ion, values in x["species_mol_L"].items():
        loc("#metric").select_option(ion)
        assert float(loc("#reading").get_attribute("title")) == values[6]
    return core.encode(davies)


def sweep(page, record, key, values):
    """Check every projection and barrier after reversing across stage switches."""
    page.locator("#metric").select_option(key)
    frames = record["result"]["frames"]
    expected = [
        {
            "cells": values(f),
            "faces": [[e["tail"], e["head"], e["state"]] for e in f["faces"]],
        }
        for f in frames
    ]
    page.locator("#frame").evaluate(
        """(el, expected) => {
          const start = el.value;
          const luminance = rgb => {
            const channels = rgb.match(/[0-9]+/g).map(x => Number(x)/255);
            return channels.reduce((sum, x, i) => sum + [0.2126,0.7152,0.0722][i] *
              (x < 0.04045 ? x/12.92 : Math.pow((x+0.055)/1.055,2.4)), 0);
          };
          const choose = i => {
            el.value = i;
            el.dispatchEvent(new Event('input'));
          };
          for (let i = expected.length - 1; i >= 0; i--) {
            choose(i);
            const {cells, faces} = expected[i];
            if (document.querySelectorAll('.cell').length !== cells.length ||
                document.querySelectorAll('.face').length !== faces.length) {
              throw Error('Changed geometry');
            }
            cells.forEach((value, n) => {
              const cell = document.getElementById('cell-' + n);
              const shown = Number(cell.firstChild.nodeValue);
              const style = getComputedStyle(cell);
              const a = luminance(style.color), b = luminance(style.backgroundColor);
              if ((Math.max(a,b)+0.05)/(Math.min(a,b)+0.05) < 4.5) {
                throw Error('Insufficient text contrast');
              }
              if (shown !== Number(value.toPrecision(3)) ||
                  !cell.title.includes(' ' + value + ' ')) throw Error('Stale cell');
            });
            for (const [tail, head, state] of faces) {
              const edge = document.getElementById('edge-' + tail + '-' + head);
              if (!edge.title.endsWith(state) || !edge.classList.contains(state.toLowerCase())) {
                throw Error('Stale face');
              }
            }
          }
          choose(start);
        }""",
        expected,
    )


def sample_rendering(page):
    """Time synchronous slider-to-layout work, excluding solver and compositor."""
    durations = page.locator("#frame").evaluate(
        """el => {
          const times = [];
          for (let pass = 0; pass < 3; pass++) {
            for (let i = 0; i <= Number(el.max); i++) {
              const t = performance.now();
              el.value = i;
              el.dispatchEvent(new Event('input'));
              document.getElementById('grid').getBoundingClientRect();
              times.push(Number((performance.now() - t).toFixed(2)));
            }
          }
          return times;
        }"""
    )
    ordered = sorted(durations)
    print(
        "Slider layout ms",
        durations,
        "nearest-rank p50/p95",
        ordered[(len(ordered) - 1) // 2],
        ordered[(95 * len(ordered) - 1) // 100],
        flush=True,
    )


def exercise(browser, url, out):
    errors = []
    page = visit(browser, url, 1390, errors)
    page.screenshot(path=out / "tracer.png", full_page=True)
    sample_rendering(page)
    expect(page.locator("#acidity-check")).to_be_hidden()
    example = export(page)
    checked(example)
    page.locator("#replay").click()
    expect(page.locator("#notice")).to_contain_text("Verified")
    assert export(page) == example
    custom = compose(page, out)
    sweep(page, custom, "B", lambda f: f["concentrations_mol_L"]["B"])
    sweep(page, custom, "A", lambda f: f["concentrations_mol_L"]["A"])
    inspect(page, custom, out)
    check_bound(page, custom, core.decode(example), out)
    fork = fork_and_restore(page, custom)
    hostile(page, core.encode(custom), fork)
    liquid_brush(page)
    solution = aqueous(page, out)
    fresh = visit(browser, url, 390, errors)
    assert fresh.evaluate("localStorage.length") == 0
    upload(fresh, solution)
    assert export(fresh) == solution
    check_width(fresh)
    fresh.locator("#fork").click()
    fresh.locator("#grid-size").click()
    fresh.locator("#nx").fill("8")
    fresh.locator("#ny").fill("4")
    fresh.locator("#clear-grid").click()
    fresh.locator("#cell-31").click()
    check_width(fresh, grid=False)
    expect(fresh.locator("#inspecting")).to_contain_text("31")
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
            print("Spatial browser controls passed.")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
