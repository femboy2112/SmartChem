import json,sys
from pathlib import Path
from collections import Counter
root=Path(sys.argv[1])
def compare(a,b,path=''):
    if type(a) is not type(b):
        yield path+"!type"
    elif isinstance(a,list):
        if len(a)!=len(b):
            yield path+"!length"
        for aa,bb in zip(a,b):
            yield from compare(aa,bb,path+"/[]")
    elif isinstance(a,dict):
        for k in a.keys()|b.keys():
            if k not in a or k not in b:
                yield path+'/'+k+('+' if k in b else '-')
            else:
                yield from compare(a[k],b[k],path+'/'+k)
    elif a!=b:
        yield path
for i in range(4):
 files=sorted(root.glob('*-'+str(i)+'.json'),key=lambda f:['db6','c96','7b9'].index(f.name[:3]))
 assert len(files)==3
 prev=None
 for f in files:
    rec=json.loads(f.read_bytes())
    if prev:
        print(i,f.name[:7],len(rec['result']['frames']),sorted(Counter(compare(prev,rec)).items()))
    prev=rec
