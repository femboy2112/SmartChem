import shutil
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from experiments.vitriol.field_e2e import LabServer, liquid_brush, visit

expect.set_options(timeout=75000)
with LabServer(0, local_declarations=True) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    errors = []
    print("Chromium", browser.version, flush=True)
    try:
        for width in [1390, 390]:
            print("Width", width, flush=True)
            page = visit(
                browser, f"http://127.0.0.1:{server.server_port}", width, errors
            )
            liquid_brush(page)
            page.close()
            assert not errors, errors
    finally:
        browser.close()
        server.shutdown()
