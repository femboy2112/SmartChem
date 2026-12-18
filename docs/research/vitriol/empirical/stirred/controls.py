"""Synthetic ion washout and documentary mutation controls. No trial predictions."""

import io
import json
import math
import sys
import zipfile
from pathlib import Path
from statistics import fmean

from experiments.sandbox_foundation.general_coupled import (
    Compartment,
    CoupledWorld,
    ExternalBoundary,
)
from experiments.sandbox_foundation.general_kernel import ChemicalSystem, Phase, Species

from .methods import (
    dashboard,
    headers,
    inspect,
    read_header,
    read_sources,
    require,
    sheffield,
    verify,
    zurich,
)


def reject(reason, probe):
    try:
        probe()
    except ValueError as exc:
        require(str(exc) == reason, "unexpected refusal")
        print("refused", reason)
    else:
        raise AssertionError("missed " + reason)


def mutate(data):
    # Test interpretation independently of outer file hashes.
    pins = json.loads(Path(__file__).with_name("sources.json").read_bytes())
    blob = data["rig-mostr.json"]
    reject(
        "source mismatch", lambda: verify(blob + b" ", pins["rig-mostr.json"]["sha256"])
    )
    reject(
        "channel mismatch",
        lambda: dashboard(blob.replace(b"_flow_rate_2", b"_flow_rate")),
    )
    reject("window mismatch", lambda: dashboard(blob.replace(b"v.windowPeriod", b"5s")))
    changed = dict(data)
    changed["rig-main.cpp"] = data["rig-main.cpp"].replace(
        b"2 * TASK_SECOND", b"5 * TASK_SECOND"
    )
    reject("period mismatch", lambda: sheffield(changed))
    changed = {**data, "PMC13196060.xml": data["PMC13141772.xml"]}
    reject("article mismatch", lambda: sheffield(changed))
    # Corrupt everything beyond the header. A full worksheet parser must fail here.
    # Relabel the three temperature columns as replicates in a separate copy.
    original = data["eth5.xlsx"]
    with zipfile.ZipFile(io.BytesIO(original)) as z:
        labels = z.read("xl/sharedStrings.xml")
        with z.open("xl/worksheets/sheet1.xml") as stream:
            prefix = read_header(stream)
    sentinel = io.BytesIO(prefix + b"unread")
    require(
        read_header(sentinel) == prefix and sentinel.tell() == len(prefix),
        "read beyond header",
    )
    reject("header missing", lambda: read_header(io.BytesIO(prefix[:-1])))

    def fixture(strings):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as z:
            z.writestr("xl/sharedStrings.xml", strings)
            z.writestr("xl/worksheets/sheet1.xml", prefix + b"<!")
        return buffer.getvalue()

    require(headers(fixture(labels)) == headers(original), "header scope changed")
    print("header extraction independent of worksheet body")
    changed = {
        **data,
        "eth5.xlsx": fixture(labels.replace(b"Normalized intensity (", b"Replicate (")),
    }
    reject("figure schema changed", lambda: zurich(changed))


def packet_means(values, sent):
    # Synthetic ideal arithmetic. The events at each send time precede the send.
    batch, reports = [], []
    for i, value in enumerate(values, 1):
        batch.append(value)
        if i in sent:
            reports.append(fmean(batch))
            batch.clear()
    return fmean(reports)


def washout():
    # Synthetic dimensions and stocks. Neither a fit nor a conductivity model.
    volume, q, initial, inlet = 0.5, 0.1, 0.001, 0.0001
    ions = [
        Species.of(e, {e: 1}, charge, Phase.AQUEOUS)
        for e, charge in (("Na", 1), ("Cl", -1))
    ]
    tank = Compartment("tank", ChemicalSystem(ions, [], volume_L=volume))
    ports = [
        ExternalBoundary(
            i.name, tank.name, i, "fixed_activity", k_transfer=q, target_conc=inlet
        )
        for i in ions
    ]
    world = CoupledWorld([tank], boundaries=ports)
    result = world.integrate(
        {tank.name: {i: initial * volume for i in ions}},
        duration=6.0,
        n_steps=60,
        scheme="monolithic",
        require_certified_execution=True,
    )
    ledger = result.receipt
    require(
        result.solver_success
        and ledger.material_balance_closed
        and ledger.execution_identity_certified,
        "incomplete integration",
    )
    times, samples = result.times, result.amounts[tank.name]
    require(
        len(times) == len(samples) == 61
        and all(abs(t - i / 10) < 1e-14 for i, t in enumerate(times)),
        "sample times",
    )
    k = q / volume
    expected = [volume * (inlet + (initial - inlet) * math.exp(-k * t)) for t in times]
    for ion in ions:
        error = max(abs(row[ion] - n) for row, n in zip(samples, expected))
        require(error < 1e-11, "state error")
        require(
            abs(ledger.external_flux[ion.name] - (expected[-1] - expected[0])) < 1e-11,
            "integrated flux",
        )
    require(
        ledger.external_flux["charge"] == 0
        and all(s[ions[0]] == s[ions[1]] for s in samples),
        "unbalanced ion flux",
    )
    print("122 synthetic amounts and two signed ion fluxes agree within 1e-11 mol")
    print("paired amounts equal at all samples, integrated charge zero")

    # Dimensionless excess over the inlet. Event ticks 1..60 at 0.1 s.
    values = [
        (row[ions[0]] / volume - inlet) / (initial - inlet) for row in samples[1:]
    ]
    first = packet_means(values[:50], {20, 40})
    ratio = math.exp(-k / 10)
    geometric = ratio * (1 - ratio**40) / (40 * (1 - ratio))
    require(abs(first - geometric) < 1e-8, "packet reference")
    continuous = -math.expm1(-5 * k) / (5 * k)
    require(abs(first - continuous) > 0.02, "continuous proxy")
    require(abs(first - fmean(values[:50])) > 0.02, "raw event proxy")
    # At 6 s, suppose the 4 s send failed. The next message pools forty
    # samples, while the first message represents twenty.
    recovered = packet_means(values, {20, 60})
    require(abs(recovered - fmean(values)) > 0.02, "unequal batch sizes")
    require(
        abs(packet_means(values, {20, 40, 60}) - fmean(values)) < 1e-14,
        "equal batch sizes",
    )
    print("nominal packet mean agrees with geometric series within 1e-8")
    print("continuous and raw five-second proxies differ by >0.02 normalized units")
    print("missed report shifts six-second mean by >0.02, equal-count control agrees")


if __name__ == "__main__":
    data = read_sources(Path(sys.argv[1]), False)
    require(
        inspect(data)
        == json.loads(Path(__file__).with_name("methods.json").read_bytes()),
        "receipt mismatch",
    )
    mutate(data)
    washout()
