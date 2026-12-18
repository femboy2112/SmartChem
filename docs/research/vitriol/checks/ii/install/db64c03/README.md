# Post-merge source install

[db64c03](commit.txt) via git archive into an empty directory, clean
Python 3.12 venv, editable install, pip check, then separate Playwright
install. [Dependencies](freeze.txt). From the source root, demo 1 →
run → replay with externally supplied pin, cmp exact. Then
`bash docs/research/vitriol/series/reproduce.sh` →
[resumed and independent replay](roundtrip.txt).

[First attempt](fresh-main-initial.log) at the two-member CLI journal
changed out of the extracted source root to write outputs. Python
could not import the experimental module there. This is a real
packaging limit. The distribution excludes research code. Repeating
[the journal](journal-main.sh) in the same environment **from the
source root** gave [three progress pins](fresh-main.log) and byte
identical final and verified states. This runs one member at a time,
without simulating a mid-step power failure.

[Chromium](browser.json) on that same source and environment passed
the `e2e` branch of [the driver](browser-check.sh). The other branches
concern additional previews. Browser and CLI exchange bytes matched
after accounting for the CLI newline. [HTTP log](browser.txt) includes
the rejection controls. [Raw digests](outputs.sha256).
