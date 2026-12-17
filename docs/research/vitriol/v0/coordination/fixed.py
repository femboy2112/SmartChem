import sys, json
from pathlib import Path
from smartchem.experiment.reaction_type_oracle import recognize_reaction_type_outcome
from smartchem.experiment.step import ExperimentStep
from smartchem.service import build_recompile_request,run_compilation,response_to_payload,load_response
from smartchem.smiles import parse_smiles
from smartchem.verification import VerificationPolicy
base=sys.argv[1]
cases={
   'hemiaminal':('CNCOC','CNCO','CO'),
   'thioacetal':('CSCOC','CSCO','CO'),
   'ketal':('COC(C)(C)OC','COC(C)(C)O','CO'),
   'spectator':('COCCOC(C)OC','OCCOC(C)OC','CO'),
   'allylic':('C=CCOP(=O)(O)O','C=CCO','OP(=O)(O)O'),
   'acyl':('O=CO[P](=O)(O)O','O=CO','OP(=O)(O)O'),
   'geminal':('NCC(O)OP(=O)(O)O','NCC(O)O','OP(=O)(O)O'),
   'alpha-halo':('FCOP(=O)(O)O','FCO','OP(=O)(O)O'),
   'penta':('O=P(O)(O)OCCN(C)(C)(C)C','OCCN(C)(C)(C)C','OP(=O)(O)O'),
   'peroxy':('CCOP(=O)(O)OO','CCO','OP(=O)(O)OO'),
   'hydrated':('CCOP(=O)(O)O','CCO','OP(=O)(O)O'),
   'swapped':('CCOP(=O)(O)O','CCOO','[PH](=O)(O)O'),
   'wrongO':('CCOP(=O)(O)[O]','CCO','OP(=O)(O)[O]'),
   'zwitterion':('O=P(O)(O)OCC[N+](C)(C)CC(=O)[O-]','OCC[N+](C)(C)CC(=O)[O-]','OP(=O)(O)O'),
}
for label,(target,alcohol,acid) in cases.items():
    try:
        t,a,b,w=map(parse_smiles,(target,alcohol,acid,'O'))
        e=ExperimentStep.assembling(t,(a,b),(t,w),reagents=())
        o=recognize_reaction_type_outcome(e)
        row=[label,o.reaction_class,o.faults]
        req=build_recompile_request('smiles:'+target,stock_materials=tuple('smiles:'+s for s in (alcohol,acid)),commodities_enabled=False,max_depth=1)
        r=run_compilation(req)
        row += [req.semantic_digest,r.search_space_status,[(x.readiness_tier,x.route_digest) for x in r.ranked_route_dossiers]]
        payload=response_to_payload(r)
        path=Path(base+'-'+label+'.json')
        path.write_text(json.dumps(payload))
        policy=VerificationPolicy(require_reexecution=True,require_canonical_transport=True,expected_request_digest=req.semantic_digest)
        assert load_response(payload,policy).receipt.satisfies(policy)
        if base=='fixed':
            src=Path('old-'+label+'.json')
            try:
                assert load_response(json.loads(src.read_text()),policy).receipt.satisfies(policy)
                row.append('legacy accepted')
            except ValueError as e:
                row.append('refused: '+str(e)[:110])
        print(json.dumps(row),flush=True)
    except Exception as err: print(json.dumps([label,'ERROR',repr(err)]),flush=True)
