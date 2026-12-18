"""Check nonlinear pH for the two closed aqueous fields, at sampled times only.

Conditional coverage uses reported inventory totals. Propagated coverage also
allows the separate transport error box. Neither covers errors in parameters,
the activity law, mesh resolution, physical measurements or any other model.
See docs/research/vitriol/acidity for the separation and uniqueness proof.
"""

import math
from decimal import ROUND_HALF_EVEN, Context
from decimal import Decimal as D
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path

from experiments.sandbox_foundation import coupled_equilibrium as laws

from . import core, field, field_bound, instrument

_KA, _K1, _K2, _KW, _A, _BETA = map(F, (1.75e-5, 10**-6.35, 10**-10.33, 1e-14, 0.509, 0.3))
_LIPSCHITZ = F(22, 25)
_WIDTH = F("1e-9")
_TOL = F("1e-8")


def _trans(fn, x, upper):
    # ln, exp and log10 are correctly rounded to nearest, ties to even.
    # Enclose both the division and the increasing function by one decimal
    # neighbor on the requested side. No ambient decimal precision is used.
    ctx = Context(prec=48, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999)
    outward = ctx.next_plus if upper else ctx.next_minus
    arg = outward(ctx.divide(D(x.numerator), D(x.denominator)))
    return F(outward(getattr(ctx, fn)(arg)))


_LN10 = (_trans("ln", F(10), False), _trans("ln", F(10), True))


def _source():
    return core._sha(core.encode([instrument._source(), field_bound._source(), core._sha(Path(__file__).read_bytes())]))


_IMPORTED = _source()


def _admit():
    system = laws.VinegarBicarbonateSystem()
    actual = (system.Ka, system.K1, system.K2, system.Kw, laws.DAVIES_A_25C, laws.C_REF)
    if tuple(F(k.value) for k in actual) != (_KA, _K1, _K2, _KW, _A, F(1)):
        raise ValueError("equilibrium constants do not match the reviewed equations")
    if not (0 <= _BETA <= F(3, 10) and 6 * _A * _LN10[1] / 8 <= _LIPSCHITZ < 1):
        raise ValueError("unverified ionic contraction")


def _sqrt_lower(x):
    scale = 1 << 160
    return F(math.isqrt((x.numerator * scale * scale) // x.denominator), scale)


def _gamma(lo, hi):
    # Enclose the two pieces separately. The Davies coefficient need not
    # be monotone over the entire admitted ionic-strength domain.
    l, r = _sqrt_lower(lo), _sqrt_lower(hi) + F(1, 1 << 160)
    s_lo, s_hi = l / (1 + l) - _BETA * hi, r / (1 + r) - _BETA * lo
    if s_lo <= 0:
        raise ValueError("unresolved Davies exponent")
    return (_trans("exp", -_A * _LN10[1] * s_hi, False),
            _trans("exp", -_A * _LN10[0] * s_lo, True))


def _carbon(h, g):
    # Relative neutral, monovalent and divalent populations are 1, x, z.
    x = _K1 / (h * g**2)
    z = x * _K2 / (h * g**4)
    return (x + 2 * z) / (1 + x + z), z / (1 + x + z)


def _charge(h, g, a, b):
    mean, _ = _carbon(h, g)
    return h - _KW / (g**2 * h) - a * _KA / (_KA + g**2 * h) + b * (1 - mean)


def _ph(lo, hi):
    return -_trans("log10", hi, True), -_trans("log10", lo, False)


def _box(model, acetate, carbon, observed, width):
    """Return verified h, I and both pH intervals for every allowed A and B."""
    h, ionic = map(F, observed[:2])
    hl, hr = h * (1 - width), h * (1 + width)
    il, ir = ionic * (1 - 2 * width), ionic * (1 + 2 * width)
    if not (0 < hl < hr and 0 < il < ir <= F(1, 2)):
        return None
    if model == "acetate-ideal":
        gl = gr = F(1)
    elif model == "acetate-davies":
        gl, gr = _gamma(il, ir)
    else:
        raise ValueError("unsupported pH law")

    # Charge increases with h and g, decreases with A, and is affine
    # (of either slope) in B. Preserve the identity Na=B in this check.
    if (max(_charge(hl, gr, acetate[0], b) for b in carbon) >= 0 or
            min(_charge(hr, gl, acetate[1], b) for b in carbon) <= 0):
        return None
    # On the charge root the ionic sum reduces to I = h + B + [CO3--].
    # Its image must be strictly inside the proposed ionic interval.
    least = hl + carbon[0] * (1 + _carbon(hr, gr)[1])
    most = hr + carbon[1] * (1 + _carbon(hl, gl)[1])
    if not il < least <= most < ir:
        return None
    return (hl, hr), (il, ir), _ph(hl * gl, hr * gr), _ph(hl, hr)


def _incomplete(reason):
    return {"status": "INCOMPLETE_REFERENCE", "reason": reason, "max_error_pH": None, "frames": []}


def _lane(spec, frames, transport=None):
    if transport is not None and transport["status"] != "ENCLOSED":
        return _incomplete("no certified transport reference")
    volume = F(spec["cell_volume_L"])
    maxima = [F(max(spec["initial_mol"][key])) for key in "AB"]
    cache, results = {}, []
    absolute = F(0)
    for frame in frames:
        proof = {k: frame[k] for k in ("index", "stage", "side", "step")}
        aq = frame["aqueous"]
        act, conc = [], []
        digest = sha256()
        if transport is not None:
            gap = transport["frames"][frame["index"]]
            if any(gap[k] != proof[k] for k in proof):
                raise ValueError("transport proof and field disagree on sample identity")
            radius = F(gap["state_error_upper_exact_mol"])
        for i in range(spec["nx"] * spec["ny"]):
            totals = [F(frame["amounts_mol"][key][i]) for key in "AB"]
            if transport is None:
                intervals = tuple((x / volume, x / volume) for x in totals)
            else:
                # Closed symmetric exchange preserves the initial range in
                # every component. Zero suffices for a conservative lower end.
                intervals = tuple((max(F(0), x - radius) / volume, min(limit, x + radius) / volume)
                                  for x, limit in zip(totals, maxima))
            if any(not 0 <= lo <= hi <= F(0.025) + F(1e-14) for lo, hi in intervals):
                return _incomplete(f"total outside domain at sample {frame['index']} cell {i}")
            observed = (aq["species_mol_L"]["H+"][i], aq["ionic_strength_M"][i],
                        aq["pH_activity"][i], aq["pH_concentration"][i])
            key = intervals, observed
            if key not in cache:
                for k in range(1 if transport is None else 8):
                    box = _box(spec["model"], *intervals, observed, _WIDTH * 10**k)
                    if box is not None:
                        break
                else:
                    return _incomplete(f"unresolved signs at sample {frame['index']} cell {i}")
                errors = [max(abs(F(p) - end) for end in pair) for p, pair in zip(observed[2:], box[2:])]
                if transport is None and max(errors) > _TOL:
                    return _incomplete(f"conditional pH tolerance exceeded at sample {frame['index']} cell {i}")
                cache[key] = (errors, core.encode([[str(l), str(r)] for l, r in box]))
            errors, witness = cache[key]
            absolute = max(absolute, *errors)
            act.append(field_bound._upper(errors[0]))
            conc.append(field_bound._upper(errors[1]))
            digest.update(witness)
        results.append({**proof, "activity_error_pH": act, "concentration_error_pH": conc,
                        "box_sha256": digest.hexdigest()})
    return {"status": "ENCLOSED", "frames": results, "max_error_pH": field_bound._upper(absolute)}


def certificate(spec, record):
    """Replay the declared aqueous field and bound both reported pH quantities."""
    if _source() != _IMPORTED:
        raise ValueError("aqueous certificate source changed after import")
    _admit()
    s = field._snapshot(spec)
    if type(s) is not dict or s.get("model") not in ("acetate-ideal", "acetate-davies"):
        raise ValueError("expected a supported aqueous field")
    projected = instrument._transport(s)
    saved = field._snapshot(record)
    core._fields(saved, "spec result verification")
    if core.encode(s) != core.encode(saved["spec"]):
        raise ValueError("wrong aqueous field for this record")
    fresh = instrument.replay(saved)
    verification = fresh["verification"]
    frames = fresh["result"]["frames"]
    transport = field_bound._bounds(projected, fresh)
    result = {
        "schema": "vitriol-acidity-bound/1", "model": s["model"],
        "source_sha256": _IMPORTED, "spec_sha256": verification["spec_sha256"],
        "record_sha256": verification["record_sha256"], "model_sha256": verification["model_sha256"],
        "transport_record_sha256": verification["transport_record_sha256"],
        "transport_proof_sha256": core._sha(core.encode(transport)),
        "empirical": "UNVERIFIED", "uncertainty": "UNKNOWN",
        "scope": "sampled pH at represented constants and implicit-water, local equilibrium",
        "conditional_basis": "reported component amounts divided by volume, exact represented values",
        "propagated_basis": "unsplit finite-volume totals at exact multiples of the declared step",
        "conditional_tolerance_pH": str(_TOL), "ionic_log_lipschitz_upper": str(_LIPSCHITZ),
        "conditional": _lane(s, frames), "propagated": _lane(s, frames, transport),
    }
    if _source() != _IMPORTED:
        raise ValueError("aqueous certificate source changed during execution")
    result["certificate_sha256"] = core._sha(core.encode(result))
    return result


def verify_certificate(spec, record, receipt):
    """Strict replay, including the failure reason of any incomplete comparison."""
    return field_bound._same(certificate(spec, record), receipt)
