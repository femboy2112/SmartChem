"""Reproduce the recognized chemical history lift and cut with a marked carrier."""
from __future__ import annotations

import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from experiments.principia.carrier import ResearchIdentityPolicy, parse_marked_smiles
from experiments.principia.history import (
    HistoryRequest,
    Material,
    Projection,
    SourceRelation,
    inventory,
    lift_history,
    modeled_step_event,
    verify_history,
)
from smartchem import category, diels_alder, smiles
from smartchem.contracts import canonical_digest
from smartchem.experiment import reaction_type_oracle
from smartchem.experiment.step import ExperimentStep
from smartchem.identity import MatchLayer


def audited_routes():
    labels = {
        "C=CC=C": "diene",
        "C=C": "alkene",
        "[H][H]": "dihydrogen",
        "C1=CCCCC1": "C6H10",
        "CC1=CCCC1": "C6H10",
        "C1CCCCC1": "cyclohexane",
        "CC1CCCC1": "methylcyclopentane",
    }
    molecules = {text: smiles.parse_smiles(text) for text in labels}
    policy = ResearchIdentityPolicy(MatchLayer.CONSTITUTION)
    materials = {}
    for text, molecule in molecules.items():
        key = policy.key(parse_marked_smiles(text))
        if key is None:
            raise ValueError(f"The marked carrier cannot resolve {text!r} at the selected layer")
        materials[molecule] = Material(key, "UNKNOWN", "virtual-compartment")
    if len(set(materials.values())) != len(labels):
        raise ValueError("The fixture requires distinct input molecular constitutions")
    rule_files = tuple((module.__name__, sha256(Path(module.__file__).read_bytes()).hexdigest())
                       for module in (reaction_type_oracle, category, diels_alder, smiles))
    rule_version = canonical_digest(("smartchem.research/history-fixture-recognizers-v1", rule_files))

    def make_event(mark, target_smiles, *reactant_smiles):
        target = molecules[target_smiles]
        reactants = tuple(molecules[text] for text in reactant_smiles)
        step = ExperimentStep.assembling(target, reactants, (target,), reagents=())
        return modeled_step_event(step, mark=mark, rule_version=rule_version, material_for=materials.__getitem__)

    first = make_event("join", "C1=CCCCC1", "C=CC=C", "C=C")
    genuine = make_event("reduce-six", "C1CCCCC1", "C1=CCCCC1", "[H][H]")
    alias = make_event("reduce-five", "CC1CCCC1", "CC1=CCCC1", "[H][H]")
    initial = inventory(Counter(materials[molecules[text]] for text in ("C=CC=C", "C=C", "[H][H]")))
    other_initial = alias.inputs
    intermediate = inventory(Counter(materials[molecules[text]] for text in ("C1=CCCCC1", "[H][H]")))
    source = SourceRelation("audited-recognizers", "1", "virtual closed stock; conditions UNKNOWN",
                            (initial, other_initial), (first, genuine, alias))
    projection = Projection(tuple((materials[molecules[text]], label) for text, label in labels.items()))
    return source, projection, initial, intermediate, (first, genuine, alias)


def run_probe() -> dict:
    source, projection, initial, intermediate, (first, genuine, alias) = audited_routes()
    start, middle = projection.observe(initial), projection.observe(intermediate)
    lawful_end, spurious_end = (projection.observe(event.outputs) for event in (genuine, alias))
    first_edge = HistoryRequest((start, middle), (first.action,))
    local_alias = HistoryRequest((middle, spurious_end), (alias.action,))
    lawful = HistoryRequest((start, middle, lawful_end), (first.action, genuine.action))
    spurious = HistoryRequest((start, middle, spurious_end), (first.action, alias.action))
    rows = {}
    for name, request in (("first_edge", first_edge), ("second_edge", local_alias),
                          ("lawful", lawful), ("spurious", spurious)):
        result = lift_history(source, projection, request)
        certificate = result.certificate
        row = {
            "status": result.status.value,
            "verification": verify_history(source, projection, request, certificate,
                                           trusted_source_digest=source.digest).value,
            "work": result.work,
            "retained_states": result.retained_states,
        }
        if hasattr(certificate, "marks"):
            row["marks"] = certificate.marks
        if hasattr(certificate, "layers"):
            row["support_sizes"] = tuple(map(len, certificate.layers))
        rows[name] = row
    return {
        "schema": "smartchem.research/history-receipt-v1",
        "source_digest": source.digest,
        "recognized_classes": (first.action, genuine.action, alias.action),
        "fixture": "modeled-events-only",
        "queries": rows,
    }


if __name__ == "__main__":
    print(json.dumps(run_probe(), indent=2, sort_keys=True))
