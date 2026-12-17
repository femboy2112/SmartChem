"""Operation XXVI REACH through public recompile on two revisions.

Run this same script from each checkout with PYTHONPATH=. and a shared
interpreter. The targeted stock arm asks existential reachability using an
ordinary explicit request. The default-stock arm tests the same witnesses
without declaring their precursors. The corpus comes from the XXVI regression.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

import smartchem
from smartchem.category import Bond, Molecule
from smartchem.experiment.reaction_type_oracle import (
    recognize_reaction_type_outcome,
    route_reaction_type_blockers,
)
from smartchem.process_constraints import ProcessBounds
from smartchem.service import (
    TransformGrammar,
    _reconstruct_dag,
    _reconstruct_route,
    build_recompile_request,
    run_compilation,
)
from smartchem.smiles import parse_smiles


@dataclass(frozen=True)
class Case:
    label: str
    target: str
    reactants: tuple[str, str]
    masked_bond: bool


MASKED = (
    Case("dimethoxymethane", "COCOC", ("COCO", "CO"), True),
    Case("acetaldehyde acetal", "CC(OC)OC", ("CC(O)OC", "CO"), True),
    Case("trimethyl orthoformate", "COC(OC)OC", ("COC(O)OC", "CO"), True),
)
POSITIVE = (
    Case("diethyl ether", "CCOCC", ("CCO", "CCO"), False),
    Case("mixed ether", "COCC", ("CO", "CCO"), False),
    Case("spectator ether", "COCCOC", ("CO", "COCCO"), False),
)

LINEAR = TransformGrammar.CAPPED_SCISSION_LINEAR
DAG = TransformGrammar.CAPPED_SCISSION_CONVERGENT


def _capped_fragment(atoms, remaining, indices, cap_atom, hydroxyl):
    index_map = {old: new for new, old in enumerate(sorted(indices))}
    elements = tuple(atoms[old] for old in sorted(indices))
    bonds = {
        Bond(index_map[b.i], index_map[b.j], b.order)
        for b in remaining if b.i in indices and b.j in indices
    }
    bonds.add(Bond(index_map[cap_atom], len(elements), 1))
    if hydroxyl:
        bonds.add(Bond(len(elements), len(elements) + 1, 1))
    return Molecule(
        elements + (("O", "H") if hydroxyl else ("H",)), frozenset(bonds),
    ).canonical()


def _marked_bond_reconstructs(target, want, *, masked: bool) -> bool:
    """Check an independent literal graph witness without the cutter or census.

    Delete a bridging C–O bond, add OH to its C and H to its O, then compare
    both capped components by canonical graph.
    """
    atoms = target.atoms
    for cut in sorted(target.bonds):
        i, j = cut.i, cut.j
        if cut.order != 1 or {atoms[i], atoms[j]} != {"C", "O"}:
            continue
        c, o = (i, j) if atoms[i] == "C" else (j, i)
        remaining = target.bonds - {cut}
        masked_here = any(
            c in (b.i, b.j) and atoms[b.j if b.i == c else b.i] in {"O", "N"}
            for b in remaining
        )
        if masked_here != masked:
            continue
        carbon_side = {c}
        while True:
            expanded = carbon_side | {
                b.j if b.i in carbon_side else b.i
                for b in remaining if b.i in carbon_side or b.j in carbon_side
            }
            if expanded == carbon_side:
                break
            carbon_side = expanded
        if o in carbon_side:
            continue
        oxygen_side = set(range(len(atoms))) - carbon_side
        observed = (
            _capped_fragment(atoms, remaining, carbon_side, c, True),
            _capped_fragment(atoms, remaining, oxygen_side, o, False),
        )
        if observed == want or observed == want[::-1]:
            return True
    return False


def probe(case: Case, grammar=LINEAR, *, arm: str = "targeted", cut_budget: int = 20_000) -> dict:
    targeted = arm in {"targeted", "truncation"}
    stock = tuple(f"smiles:{x}" for x in dict.fromkeys(case.reactants)) if targeted else ()
    knobs = {
        "stock_materials": stock,
        "commodities_enabled": arm == "default-stock",
        "helper_reagents": ("water",),
        "max_depth": 1,
        "max_routes": 100,
        "cut_budget": cut_budget,
        "grammar": grammar,
        "process": ProcessBounds(max_total_minutes=240),
    }
    req = build_recompile_request(f"smiles:{case.target}", **knobs)
    response = run_compilation(req)
    ir = response.compilation_ir
    dossiers = response.ranked_route_dossiers if grammar is LINEAR else response.ranked_dag_dossiers
    rebuild = _reconstruct_route if grammar is LINEAR else _reconstruct_dag
    admitted = response.admissible_route_digests if grammar is LINEAR else response.admissible_dag_digests
    water = parse_smiles("O").canonical()
    target = parse_smiles(case.target).canonical()
    want = tuple(parse_smiles(s).canonical() for s in case.reactants)
    if not _marked_bond_reconstructs(target, want, masked=case.masked_bond):
        raise ValueError(f"{case.label}: fixture lacks its declared independent cut witness")

    witnesses = []
    for dossier in dossiers:
        route = rebuild(dossier.replay_payload)
        if route.digest != dossier.route_digest:
            raise ValueError(f"{case.label}: a dossier replay digest disagrees")
        if len(route.steps) != 1:
            continue
        step = route.steps[0]
        observed = tuple(m.canonical() for m in step.reactants)
        products = tuple(m.canonical() for m in step.products)
        if (observed != want and observed != want[::-1]) or (products not in ((target, water), (water, target))):
            continue
        recognition = recognize_reaction_type_outcome(step)
        witnesses.append({
            "digest": route.digest,
            "recognition": recognition.reaction_class,
            "recognizer_error": recognition.is_internal_error,
            "blocked": bool(route_reaction_type_blockers(route)),
            "ranked_readiness": getattr(dossier, "readiness_tier", None),
            "fit_status": dossier.fit_status,
            "admitted": route.digest in admitted,
        })

    receipt = ir.search_receipt if ir else None
    candidate_digests = tuple(c.candidate_digest for c in ir.candidates) if ir else ()
    fully_observed = {d.route_digest for d in dossiers} == set(candidate_digests)
    if witnesses:
        wrongly_recognized = any(
            "etherification" in (w["recognition"] or "") and not w["blocked"] for w in witnesses
        )
        verdict = "LIVE" if case.masked_bond and wrongly_recognized else "WITNESS_EMITTED"
    elif ir and ir.complete_within_bounds and fully_observed:
        verdict = "ABSENT_WITHIN_BOUNDS"
    else:
        verdict = "UNRESOLVED"
    return {
        "case": asdict(case),
        "arm": arm,
        "request": {**knobs, "grammar": grammar.value, "process": {"max_total_minutes": 240}},
        "outcome": response.outcome.value,
        "search_space_status": response.search_space_status,
        "request_digest": req.semantic_digest,
        "result_digest": response.result_digest,
        "receipt": asdict(receipt) if receipt else None,
        "candidate_digests": candidate_digests,
        "admitted": admitted,
        "all_candidates_replayed": fully_observed,
        "witnesses": witnesses,
        "verdict": verdict,
    }


def run() -> dict:
    package_source = Path(smartchem.__file__).resolve()
    repo = package_source.parent.parent
    revision = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    rows = [
        probe(case, grammar, arm=arm)
        for grammar in (LINEAR, DAG)
        for case in MASKED + POSITIVE
        for arm in ("targeted", "default-stock")
    ]
    rows.extend(probe(MASKED[0], grammar, arm="no-stock") for grammar in (LINEAR, DAG))
    rows.extend(probe(MASKED[0], grammar, arm="truncation", cut_budget=1) for grammar in (LINEAR, DAG))
    return {"revision": revision, "package_version": smartchem.__version__, "rows": rows}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
