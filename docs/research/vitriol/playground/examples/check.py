"""Reproduce the three Playground files without importing any submitted code."""

import argparse
import hashlib
import re
import shutil
import signal
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from experiments.vitriol import core, discover, discover_plan, sugar
from experiments.vitriol.play_e2e import download, expect_crystals, invoke, opened, wait

HERE = Path(__file__).resolve().parent
CLI = [sys.executable, "-m", "experiments.vitriol"]


def cases():
    yield (
        "glasses",
        "sugar",
        sugar,
        {
            **sugar.example(),
            "steps": [
                {"op": "temperature", "value": 50},
                {"op": "temperature", "value": 10},
                {"op": "separate", "keep": "liquid"},
            ],
        },
    )
    yield (
        "atoms",
        "discover",
        discover,
        {
            "schema": "vitriol-discover/1",
            "query": "C6H12O6",
        },
    )
    yield (
        "partners",
        "plan",
        discover_plan,
        {
            "schema": "vitriol-discover-plan/1",
            "start": "acetic_acid",
            "direction": "from",
            "steps": [
                {"path": "vitriol-bridge/1/transfer", "next": "hydronium"},
                {
                    "path": "smartchem.research/proton-transfer-v1/accept",
                    "next": "carbonic",
                },
            ],
        },
    )


def check(value, message):
    if not value:
        raise ValueError(message)


def records(generate):
    files = {}
    for name, command, module, spec in cases():
        rec = module.run(spec)
        raw = core.encode(rec)
        path = HERE / (name + ".json")
        if generate:
            with path.open("xb") as out:
                out.write(raw)
        check(raw == path.read_bytes(), "changed file: " + name)
        pin = rec["verification"]["record_sha256"]
        check(core.encode(module.replay(rec, expected_sha256=pin)) == raw, name)
        for args, payload in [
            ([command + "-run", "-"], core.encode(spec)),
            ([command + "-replay", str(path), "--pin", pin], b""),
        ]:
            result = subprocess.check_output(CLI + args, input=payload, timeout=90)
            check(result == raw + b"\n", name + " CLI mismatch")
        print(
            name, "file sha256", hashlib.sha256(raw).hexdigest(), "pin", pin, flush=True
        )
        files[name] = raw
    return files


@contextmanager
def serve(mode):
    cmd = CLI + ["serve", "--port", "0", *mode]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        try:
            line = proc.stdout.readline().decode("ascii").strip()
            match = re.fullmatch(
                r"SmartChem research workbench at (http://127\.0\.0\.1:\d+/)", line
            )
            check(match, "no local server")
            yield match.group(1)
        finally:
            proc.send_signal(signal.SIGINT)
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                raise
            check(proc.returncode == 0, "server exit")


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--generate", action="store_true", help="create new files only")
    files = records(cli.parse_args().generate)
    expect.set_options(timeout=69000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        print("Chromium", browser.version, flush=True)
        for mode in ([], ["--warm-play"]):
            with serve(mode) as url:
                page = browser.new_page()
                errors = []
                page.on("pageerror", lambda e, log=errors: log.append(str(e)))
                page.set_default_timeout(75000)
                page.goto(url + "play")
                wait(page)
                for name, raw in files.items():
                    opened(page, raw)
                    check(download(page) == raw, name + " browser mismatch")
                    if name == "glasses":
                        expect_crystals(page, 0)
                        invoke(page, "#swap")
                        expect_crystals(page, 24.75)
                        invoke(page, "#water")
                        invoke(page, "#join")
                        expect_crystals(page, 5.7)
                    elif name == "atoms":
                        expect(page.locator("#routes")).to_be_hidden()
                        expect(page.locator("#composition")).to_contain_text(
                            "180.156 g/mol"
                        )
                    else:
                        expect(page.locator("#material")).to_have_text("Carbonic acid")
                    print("serve", *mode, name, "passed", flush=True)
                check(not errors, str(errors))
                page.close()
        browser.close()


if __name__ == "__main__":
    main()
