"""Exercise two launches of the same clean source archive, with no install on restart."""

import os
import signal
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[5]


def launch(tree, browser, offline):
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    if offline:
        env.update(PIP_NO_INDEX="1", PIP_NO_CACHE_DIR="1", PIP_FIND_LINKS="")
    proc = subprocess.Popen(
        ["bash", str(tree / "play.sh")], cwd=tree.parent, env=env,
        stdout=subprocess.PIPE, text=True, start_new_session=True,
    )
    page = browser.new_page(viewport={"width": 390, "height": 844})
    try:
        for line in proc.stdout:
            if line.startswith("Simple mode"):
                print(line.strip(), "offline" if offline else "first run", flush=True)
                break
        else:
            raise RuntimeError(f"launch failed with exit code {proc.wait()}")
        page.goto("http://127.0.0.1:8765/play")
        expect(page.locator("#heat")).to_be_enabled(timeout=60000)
        page.locator("#heat").click()
        expect(page.locator("#heat")).to_be_enabled(timeout=60000)
        expect(page.locator("#heat")).to_have_text("Cool down", timeout=60000)
        page.locator("#find-tab").click()
        expect(page.locator("#random")).to_be_visible()
    finally:
        page.close()
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGINT)
            proc.wait(timeout=10)
    assert proc.returncode == 0


def main():
    print(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip())
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        tree = Path(tmp) / "lab with spaces"
        archive = Path(tmp) / "source.zip"
        subprocess.run(["git", "archive", "-o", archive, "HEAD"], cwd=root, check=True)
        with ZipFile(archive) as source:
            source.extractall(tree)
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        print(sys.version, browser.version, flush=True)
        launch(tree, browser, False)
        launch(tree, browser, True)
        browser.close()
        print("Both launches passed")


if __name__ == "__main__":
    main()
