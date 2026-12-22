"""Validação geométrica de um projeto JSON (cômodos poligonais incluídos)."""
import json,sys
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
S=json.load(open(sys.argv[1]))
def poly(r):
    if r.get('loops'):return unary_union([Polygon(l) for l in r['loops']])
    return box(r['x'],r['y'],r['x']+r['w'],r['y']+r['h'])
bad=0
R=[r for r in S['rooms'] if r['kind']!='toldo']
for i in range(len(R)):
    for j in range(i+1,len(R)):
        a,b=R[i],R[j]
        if {a['name'],b['name']}=={'Deck','Piscina'}:continue
        o=poly(a).intersection(poly(b)).area
        if o>.01:print('SOBREPÕE',a['name'],'x',b['name'],round(o,3));bad+=1
for w in S['walls']:
    t=w['t']/2
    if abs(w['x1']-w['x2'])<1e-9:g=box(w['x1']-t+.01,min(w['y1'],w['y2'])+.01,w['x1']+t-.01,max(w['y1'],w['y2'])-.01)
    else:g=box(min(w['x1'],w['x2'])+.01,w['y1']-t+.01,max(w['x1'],w['x2'])-.01,w['y1']+t-.01)
    for r in R:
        o=g.intersection(poly(r)).area
        if o>.005:print('PAREDE',w['id'],'invade',r['name'],round(o,3));bad+=1
import math
for o in S['ops']:
    w=next(x for x in S['walls'] if x['id']==o['wall']);L=math.hypot(w['x2']-w['x1'],w['y2']-w['y1'])
    sp=o['w']+(2*o.get('fix',0) if o['type']=='pivotante' else 0)
    if o['off']-sp/2<-1e-6 or o['off']+sp/2>L+1e-6:print('ABERTURA fora',o['id']);bad+=1
for n in sys.argv[2:]:
    print(n.ljust(18),' + '.join(f"{poly(r).area:.2f}" for r in S['rooms'] if r['name']==n))
print('PROBLEMAS: %d'%bad if bad else 'GEOMETRIA OK')
