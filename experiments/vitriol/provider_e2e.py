"""Offline two-provider workflow. Requires the optional Playwright harness."""

import argparse
import json
import shutil
import tempfile
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from experiments import vitriol_provider as provider
from .server import LabServer


def exercise(browser, url, out):
    errors = []

    def page(width):
        p = browser.new_page(viewport={"width": width, "height": 900})
        p.set_default_timeout(75000)
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on(
            "request",
            lambda r: (
                errors.append(r.url)
                if not r.url.startswith(url) and not r.url.startswith("blob:")
                else None
            ),
        )
        p.goto(url + "#compiler")
        expect(p.locator("#graph button").first).to_be_visible()
        p.locator("#provider").select_option("addition")
        return p

    desk = page(1340)
    loc = desk.locator
    loc("#formal-run").click()
    expect(loc("#formal-status")).to_contain_text("Exact round trip")
    loc(".event .arrow").last.click()
    expect(loc("#graph-detail")).to_contain_text("inverse_atom_map")
    desk.screenshot(path=out / "provider.png", full_page=True)
    file = out / "formal.json"
    with desk.expect_download() as dl:
        loc("#formal-export").click()
    dl.value.save_as(file)
    raw = file.read_bytes()
    expected = provider.run(provider.example())
    assert raw == provider.encode(expected)
    loc("#configuration").select_option("R")
    loc("#isotope").select_option("")
    loc("#formal-op").select_option("decompile")
    loc("#formal-run").click()
    expect(loc("#formal-status")).to_contain_text("decompile · FORMAL_CANDIDATE")
    expect(loc("#graph")).to_contain_text("(R)-malate")
    loc("#formal-op").select_option("search")
    loc("#formal-budget").select_option("2")
    loc("#formal-run").click()
    expect(loc("#formal-status")).to_contain_text("INCOMPLETE")
    expect(loc("#graph")).to_contain_text("No route")
    loc("#formal-budget").select_option("128")
    loc("#formal-run").click()
    expect(loc("#formal-status")).to_contain_text("EXHAUSTED")
    expect(loc("#formal-status")).to_contain_text("showing first")
    loc("#formal-op").select_option("recompile")
    loc("#water-cell").select_option("")
    loc("#formal-run").click()
    expect(loc("#formal-status")).to_contain_text("missing joint inventory")
    expect(loc("#graph button")).to_have_count(0)
    expect(loc("#formal-export")).to_be_hidden()
    loc("#provider").select_option("proton")
    expect(loc("#graph button").first).to_be_visible()
    desk.close()

    phone = page(375)
    loc = phone.locator
    loc("#formal-file").set_input_files(file)
    expect(loc("#formal-status")).to_contain_text("Imported record replayed")
    expect(loc("#formal-status")).to_contain_text(
        expected["verification"]["record_sha256"][:12]
    )
    assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth")
    phone.screenshot(path=out / "provider-phone.png", full_page=True)
    mutant = json.loads(raw)
    mutant["result"]["round_trip"] = False
    loc("#formal-file").set_input_files(
        {
            "name": "bad.json",
            "mimeType": "application/json",
            "buffer": provider.encode(mutant),
        }
    )
    expect(loc("#formal-status")).to_contain_text("No record")
    expect(loc("#graph button")).to_have_count(0)
    expect(loc("#formal-export")).to_be_hidden()
    phone.close()
    assert not errors, errors
    print(
        "desktop and mobile, both registries, file parity, inverse, bounded search, refusal and mutation passed"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    expect.set_options(timeout=75000)
    with (
        LabServer(0) as server,
        tempfile.TemporaryDirectory() as tmp,
        sync_playwright() as pw,
    ):
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            out = args.screenshots or Path(tmp)
            out.mkdir(parents=True, exist_ok=True)
            browser = pw.chromium.launch(
                executable_path=shutil.which("chromium"), headless=True
            )
            exercise(browser, f"http://127.0.0.1:{server.server_port}/", out)
            browser.close()
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
