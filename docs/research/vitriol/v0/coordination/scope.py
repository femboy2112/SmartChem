from smartchem.smiles import parse_smiles as p
from smartchem.experiment.reaction_type_oracle import recognize_reaction_type_outcome
from smartchem.experiment.step import ExperimentStep
for text in ("OCCN(C)(C)=O","OCC[N+](C)(C)[O-]","OCCN(C)C","OCCN=O","OCC[N+](=O)[O-]","OCCN(=O)=O"):
 t=p("O=P(O)(O)"+text)
 step=ExperimentStep.assembling(t,(p(text),p("OP(=O)(O)O")),(t,p("O")))
 r=recognize_reaction_type_outcome(step)
 print(text,r.is_match,r.faults)
