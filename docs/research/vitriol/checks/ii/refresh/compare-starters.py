from pathlib import Path
import sys,json
def walk(x,y,key=''):
    if type(x)!=type(y): raise ValueError(key+' type')
    elif isinstance(x,dict):
        if x.keys()!=y.keys(): raise ValueError(key+' keys')
        for k in x: yield from walk(x[k],y[k],key+'/'+k)
    elif isinstance(x,list):
        for i,(a,b) in enumerate(zip(x,y,strict=True)): yield from walk(a,b,key+'/'+str(i))
    elif json.dumps(x)!=json.dumps(y): yield (key,x,y)
for f in sorted(Path(sys.argv[1]).glob('*.json')):
    print(f.name)
    for item in walk(json.loads(f.read_bytes()),json.loads((Path(sys.argv[2])/f.name).read_bytes())):
        print(*item)
