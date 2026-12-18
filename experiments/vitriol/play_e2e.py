"""Real browser checks for the Playground. Requires Chromium and Playwright."""

import argparse
import json
import shutil
import tempfile
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from . import core, discover, sugar
from .server import LabServer


def wait(page):
    page.locator("#mixture:not([inert])").wait_for(state="attached")
    if page.locator("#status.error").is_visible():
        raise AssertionError(page.locator("#message").inner_text())


def invoke(page, selector):
    page.locator(selector).click()
    wait(page)


def opened(page, data, *, valid=True):
    page.locator("#file").set_input_files(
        {"name": "copied.json", "mimeType": "application/json", "buffer": data}
    )
    if valid:
        expect(page.locator("#message")).to_contain_text("Checked and reopened")
        wait(page)
    else:
        expect(page.locator("#status.error")).to_be_visible()
    page.locator("#cancel").click()


def download(page):
    with page.expect_download() as event:
        page.locator("#save").click()
    return event.value.path().read_bytes()


def layout(page, widths):
    for width in widths:
        page.set_viewport_size({"width": width, "height": 930})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), width


def expect_crystals(page, value):
    expect(page.locator(".glass").first.locator('[data-amount="crystals_g"]')).to_have_text(f"{value} g")


def mixture_workflow(page, out):
    expect_crystals(page, 18.05)
    layout(page, (320, 360, 390, 520, 820, 821, 950, 1390))
    page.screenshot(path=out / "start.png", full_page=True)
    invoke(page, "#pin")
    invoke(page, "#heat")
    expect_crystals(page, 0)
    expect(page.locator("#crystals")).to_be_disabled()
    invoke(page, "#heat")
    expect_crystals(page, 24.75)
    invoke(page, "#liquid")
    expect_crystals(page, 0)
    expect(page.locator(".saved")).to_contain_text("24.75 g")
    layout(page, (320, 390))
    page.screenshot(path=out / "separated-phone.png", full_page=True)
    invoke(page, "#swap")
    expect_crystals(page, 24.75)
    invoke(page, "#water")
    expect_crystals(page, 5.7)
    invoke(page, "#join")
    expect_crystals(page, 5.7)
    expect(page.locator(".saved")).to_have_count(0)
    expect(page.locator("#difference")).to_contain_text("5.7 g")
    before = download(page)
    spec = sugar.example()
    spec["steps"] = [
        {"op": "temperature", "value": 50}, {"op": "temperature", "value": 10},
        {"op": "separate", "keep": "liquid"}, {"op": "swap"},
        {"op": "water", "value": 10}, {"op": "recombine"},
    ]
    assert before == core.encode(sugar.run(spec))
    invoke(page, "#undo")
    expect(page.locator(".saved")).to_have_count(1)
    invoke(page, "#redo")
    assert before == download(page)
    invoke(page, "#steps li:nth-child(2) button")
    invoke(page, "#sugar")
    after = download(page)
    assert core.decode(after)["spec"]["steps"] == [spec["steps"][0], {"op": "sugar", "value": 10}]
    invoke(page, "#branches button:first-of-type")
    assert before == download(page)
    opened(page, after)
    assert after == download(page)
    forged = json.loads(before)
    forged["result"]["frames"][0]["active"]["water_g"] = 4
    del forged["verification"]["record_sha256"]
    forged["verification"]["record_sha256"] = core._sha(core.encode(forged))
    for blob in (core.encode(forged), b'{"spec":null,' + before[1:]):
        opened(page, blob, valid=False)
        assert after == download(page)
    # Force a cancellation before the response arrives, without changing
    # worker behavior or the unmodified records used for the parity checks.
    page.route("**/api/sugar-run", lambda route: None)
    page.locator("#water").click()
    page.locator("#cancel").click()
    expect(page.locator("#message")).to_contain_text("Cancelled")
    page.unroute("**/api/sugar-run")
    page.locator("#cancel").click()
    assert after == download(page)
    invoke(page, "#new summary")
    page.locator("#start-water").fill("25")
    page.locator("#start-sugar").fill("60")
    invoke(page, "#restart")
    expect_crystals(page, 9.025)
    print("Warm, cool, separate, switch, add, combine, undo, branch, compare, replay, cancel and refuse passed.")


def lookup(page, name):
    page.locator("#query").fill(name)
    invoke(page, "#lookup .primary")


def discovery(page, out):
    invoke(page, "#find-tab")
    lookup(page, "<test-unknown>")
    expect(page.locator("#match")).to_have_text("Outside the collection")
    expect(page.locator("#routes")).to_be_hidden()
    lookup(page, "CH3COOH")
    expect(page.locator("#material")).to_have_text("Acetic acid")
    expect(page.locator("#routes")).to_be_visible()
    lookup(page, "CH3CoOH")
    expect(page.locator("#composition")).to_contain_text("cobalt")
    expect(page.locator("#routes")).to_be_hidden()
    assert core.decode(download(page))["result"]["matches"] == []
    lookup(page, "CH₃COOH")
    expect(page.locator("#material")).to_have_text("Acetic acid")
    expect(page.locator("#routes")).to_be_visible()
    lookup(page, "CH₃CoOH")
    expect(page.locator("#composition")).to_contain_text("cobalt")
    expect(page.locator("#routes")).to_be_hidden()
    lookup(page, "C6H12O6")
    expect(page.locator("#composition")).to_contain_text("180.156 g/mol")
    expect(page.locator("#routes")).to_be_hidden()
    assert core.decode(download(page))["result"]["paths"] == []
    lookup(page, "formula:O")
    expect(page.locator("#composition")).to_contain_text("oxygen")
    expect(page.locator("#routes")).to_be_hidden()
    lookup(page, "malate")
    expect(page.locator("#choices button")).to_have_count(4)
    expect(page.locator("#routes")).to_be_hidden()
    lookup(page, "H2O")
    expected = discover.run({"schema": "vitriol-discover/1", "query": "H2O"})
    assert download(page) == core.encode(expected)
    expect(page.locator(".path")).to_have_count(4)
    invoke(page, "#into")
    expect(page.locator(".path")).to_have_count(1)
    invoke(page, "#random")
    expect(page.locator("#material")).not_to_have_text("Water")
    lookup(page, "CC(=O)O")
    expect(page.locator("#material")).to_have_text("Acetic acid")
    expect(page.locator("#links")).to_contain_text("heat or separate")
    layout(page, (320, 390, 801, 1120))
    page.screenshot(path=out / "paths.png", full_page=True)
    print("Unknown, ambiguous, random, exact formula, controlled structure and both directions passed.")


def partners(page, out):
    """An incident product need not receive any atoms from the clicked input."""
    from . import discover_plan

    for start, follow in (("water", "lactate"), ("¹³C-lactate", "water")):
        lookup(page, start)
        invoke(page, f'[data-follow="{follow}"]')
        plan = discover_plan.replay(core.decode(download(page)))
        proof = plan["result"]["paths"][0]["proof"]
        # Acid atoms occupy 0..11 and water occupies 12..14.
        # Lactate occupies 0..10. All three water atoms land in hydronium.
        assert proof["atom_map"][12:] == [11, 12, 13]
        joint = page.locator("#joint")
        print("One-step path", joint.inner_text())
        assert "Water → ¹³C-lactate" not in joint.inner_text().splitlines()
        expect(joint.locator("ol li")).to_have_text(
            ["¹³C-lactic acid + Water → ¹³C-lactate + Hydronium"]
        )
        layout(page, (320, 390, 1120))
    joint.screenshot(path=out / "partners.png")
    print("Water and lactate share a step without atom transfer in this map.")


def chain(page, out):
    from . import discover_plan

    invoke(page, '[data-follow="hydronium"]')
    invoke(page, '[data-follow="carbonic"]')
    equations = [
        "Acetic acid + Water → Acetate + Hydronium",
        "Hydronium + Bicarbonate → Water + Carbonic acid",
    ]
    expect(page.locator("#joint ol li")).to_have_text(equations)
    expect(page.locator("#joint")).to_contain_text("Bicarbonate")
    data = download(page)
    plan = discover_plan.replay(core.decode(data))
    assert len(plan["spec"]["steps"]) == 2
    assert plan["result"]["required"] == {"acetic_acid": 1, "water": 1, "bicarbonate": 1}
    assert "hydronium" not in plan["result"]["required"]
    page.screenshot(path=out / "chain.png", full_page=True)
    invoke(page, "#joint button:first-child")
    expect(page.locator("#material")).to_have_text("Hydronium")
    opened(page, data)
    assert data == download(page)
    expect(page.locator("#joint ol li")).to_have_text(equations)
    lookup(page, "carbonic acid")
    invoke(page, "#into")
    invoke(page, '[data-follow="hydronium"]')
    invoke(page, '[data-follow="acetic_acid"]')
    expect(page.locator("#joint ol li")).to_have_text(equations)
    backward = discover_plan.replay(core.decode(download(page)))
    assert backward["result"]["required"] == plan["result"]["required"]
    assert backward["result"]["final"] == plan["result"]["final"]
    print("Two-link prerequisite and product paths agree on overall inventory.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--one-step", action="store_true")
    parser.add_argument("--warm-play", action="store_true")
    args = parser.parse_args()
    expect.set_options(timeout=65000)
    errors = []
    with tempfile.TemporaryDirectory() as tmp, LabServer(0, warm_play=args.warm_play) as server, sync_playwright() as pw:
        out = args.screenshots or Path(tmp)
        out.mkdir(exist_ok=True, parents=True)
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        try:
            page = browser.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.set_default_timeout(75000)
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            expect(page.locator(".simple-link")).to_be_visible()
            layout(page, (320, 390, 801, 950, 1100))
            page.locator(".simple-link").click()
            expect(page.locator(".glass")).to_be_visible()
            mixture_workflow(page, out)
            discovery(page, out)
            if not args.one_step:
                chain(page, out)
                partners(page, out)
            invoke(page, "#mix-tab")
            expect_crystals(page, 9.025)
            assert not errors, errors
            if args.warm_play:
                assert server.warm.completed >= 25 and not server.warm.disabled
                print("Warm requests", server.warm.completed)
            print("Playground passed", browser.version, "one-step only" if args.one_step else "including joint paths")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
