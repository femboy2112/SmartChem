"""Replay active observation on source-bound SmartChem research fixtures."""
import json
from dataclasses import asdict, replace

from experiments.principia.carrier import ResearchIdentityPolicy, parse_marked_smiles
from experiments.principia.history import HistoryRequest, lift_history
from experiments.principia.history_capsule import pack_lifts, unpack_lifts
from experiments.principia.inventory_quotient import inventory_machine
from experiments.principia.observer import Observer, Probe, Rival
from experiments.principia.quotient import distinguish, minimize, verify_quotient
from experiments.principia_history import audited_routes
from smartchem.contracts import canonical_digest
from smartchem.identity import MatchLayer


def run_probe():
    source, projection, initial, middle, (first, genuine, alias) = audited_routes()
    comparison = replace(source, initial=(middle, alias.inputs))
    machine = inventory_machine(comparison, projection, horizon=1)
    left, right = machine.states[:2]
    assert left.observation == right.observation
    quotient = minimize(machine)
    assert verify_quotient(machine, quotient, trusted_source=machine.source_digest)
    separator = distinguish(machine, left.key, right.key)
    assert separator.depth == 1

    long_request = HistoryRequest(
        tuple(map(projection.observe, (initial, middle, genuine.outputs))),
        (first.action, genuine.action),
    )
    short_request = HistoryRequest(
        tuple(map(projection.observe, (alias.inputs, alias.outputs))), (alias.action,),
    )
    requests = (long_request, short_request, long_request)
    certificates = tuple(lift_history(source, projection, request).certificate for request in requests)
    capsule = pack_lifts(source, projection, requests, certificates, trusted_source_digest=source.digest)
    assert unpack_lifts(source, projection, requests, capsule,
                        trusted_source_digest=source.digest, trusted_capsule_digest=capsule.digest) == certificates

    molecules = tuple(map(parse_marked_smiles, ("N[C@@](F)(Cl)Br", "N[C@](F)(Cl)Br", "NC(F)(Cl)Br")))
    constitution = ResearchIdentityPolicy(MatchLayer.CONSTITUTION)
    configuration = ResearchIdentityPolicy(MatchLayer.CONFIGURATION)
    common, alternate, unmarked = map(constitution.key, molecules)
    left_mark, right_mark, unknown = map(configuration.key, molecules)
    assert common == alternate == unmarked and left_mark != right_mark and unknown is None
    probes = (
        Probe("constitution", 1, (common,), "SMILES graph"),
        Probe("configuration", 2, (left_mark, right_mark), "SMILES stereo coordinates"),
    )
    exact_rivals = (
        Rival("first declaration", "supply matches", (frozenset({common}), frozenset({left_mark}))),
        Rival("opposite declaration", "supply differs", (frozenset({common}), frozenset({right_mark}))),
    )
    snapshot = canonical_digest(("experiments.principia.observer-fixture.v1", molecules))
    observer = Observer(snapshot, probes, exact_rivals)
    plan = observer.plan()
    assert plan is not None and plan.probe == "configuration"
    ambiguous = replace(observer, rivals=exact_rivals + (
        Rival("unmarked declaration", "supply unresolved", (frozenset({common}), None)),
    ))
    assert ambiguous.plan() is None
    return {
        "schema": "experiments.principia.observer-receipt-v1",
        "inventory": {
            "source_digest": comparison.digest,
            "machine_digest": machine.digest,
            "same_immediate_observation": left.observation,
            "separator": asdict(separator),
            "quotient": asdict(quotient),
        },
        "capsule": {
            "source_digest": source.digest,
            "archive_digest": capsule.digest,
            "expanded_positions": sum(len(cert.inventories) for cert in certificates),
            "retained_nodes": len(capsule.nodes),
            "ordered_routes_exact": True,
        },
        "observer": {
            "snapshot": snapshot,
            "minimum_worst_cost": plan.cost,
            "selected_probe": plan.probe,
            "missing_distinctions_with_unmarked_configuration": list(map(asdict, ambiguous.ambiguities())),
        },
    }


if __name__ == "__main__":
    print(json.dumps(run_probe(), indent=2, sort_keys=True))
