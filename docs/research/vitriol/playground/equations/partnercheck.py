from experiments.vitriol.play_e2e import LabServer, Thread, partners, sync_playwright, shutil, wait, Path
import os

with LabServer(0) as service, sync_playwright() as pw:
    Thread(target=service.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    try:
        page = browser.new_page(viewport={"width": 390, "height": 810})
        page.set_default_timeout(65000)
        print("Chromium", browser.version)
        page.goto(f"http://127.0.0.1:{service.server_port}/play#paths")
        wait(page)
        partners(page, Path(os.environ["TMPDIR"]) / "red")
    finally:
        browser.close()
        service.shutdown()
