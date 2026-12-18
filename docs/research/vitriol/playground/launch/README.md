# Start from an extracted source archive

[play.sh](../../../../../play.sh) uses Bash and Python 3.12 with venv.
Launch only a trusted source tree. Use a fresh folder for each revision.
The script creates an editable installation under
`.smartchem-play/.venv`. It uses the system's configured package index
or local wheel cache. No elevated privileges or other Python environment
are needed. The first start is a normal installation with dependency
resolution. For a pinned run use the separate reproducibility controls.

[check.py](check.py) extracts a Git archive into a path containing
spaces and starts the script from a different directory. It opens the
page on a phone-sized viewport, heats the glass, checks the next choice,
switches to molecule search, sends SIGINT and checks the exit. The
second run disables the package index, finder locations and pip cache.
This tests setup reuse. It does not simulate an isolated network.

[Missing test browser](missing-browser.log) records the first harness
failure. After selecting system Chromium, [f57db75](before.log)
failed because the launcher was absent. [6662a48](after.log)
passed both launches with the same folder. To repeat, leave port 8765
free and use a Linux checkout with Playwright and Chromium.

```bash
python docs/research/vitriol/playground/launch/check.py
```
