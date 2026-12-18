# Independent production case accounting

This is a supplementary test of the logs produced by scripts/run_suite.sh.
Freeze before comparing case sets. For each pinned checkout and interpreter,
collect exactly the tracked tests/test_*.py files using pytest collection only
in the environment used by that run. Keep import-time skips separate. Capture
node identifiers before executing a full membership comparison. Account for
every tracked module and require the XML union across batches to have identical
case membership and multiplicity. Retain skips, reasons, errors and failures.
Reject unexplained collection differences, malformed XML, duplicate cases,
a missing file, a swapped result, a child failure hidden behind a green
summary or tampered suite counts. Test failures and omitted results on
private copies only. Check case membership and outcome changes between
the two clean environments at the exact candidate source. These checks
say nothing about the empirical lane. Production compatibility additionally
requires the original runner, its benchmark and exact source qualification.
