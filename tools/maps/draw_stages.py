"""Step 1: draws all stage maps into poptracker/images/maps. Needs Pillow and GAME_WIN."""
import sys;from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent;sys.path.insert(0,str(ROOT/'worlds/goblin_sword'))
from maps import *
import data,json,os
from multiprocessing import Pool
OUT=str(ROOT/'poptracker/images/maps');os.makedirs(OUT,exist_ok=True)
K=3
def one(ws):
    w,s=ws;n=f'r_{w}_{s}';S=draw(n);cr=fr(SPR.index('s_crystal'));ch=fr(SPR.index('s_tresure_chest_idle'))
    I=inst(n);T=sorted(((x*x+y*y,x,y) for o,x,y,*_ in I if o=='o_treasure'));assert len(T)==2,(ws,T)
    X=sorted((x,y) for o,x,y,*_ in I if o=='o_crystal');assert tuple(X)==data.CRYSTALS[ws],(ws,X)
    for _,x,y in T:
        ox,oy=ORG(SPR.index('s_tresure_chest_idle'));S.alpha_composite(ch,(max(0,x-ox),max(0,y-oy)))
    for x,y in X:
        ox,oy=ORG(SPR.index('s_crystal'));S.alpha_composite(cr,(max(0,x-ox),max(0,y-oy)))
    P=[(x,y) for o,x,y,*_ in I if o=='o_player']
    size=(round(S.width/K),round(S.height/K))
    im=S.convert('RGB').resize(size,Image.LANCZOS);q=im.quantize(120,dither=Image.Dither.NONE)
    # keep the path yellow out of the averaging
    pal=(q.getpalette()+[0]*768)[:360]+[255,225,74, 20,20,28, 200,176,62, 137,122,51, 228,201,68, 80,74,40, 255,74,61, 137,47,45];P0=Image.new('P',(1,1));P0.putpalette(pal+pal[:3]*128)
    im=im.quantize(palette=P0,dither=Image.Dither.NONE);im.save(f'{OUT}/{w}-{s}.png',optimize=True,bits=8)
    return f'{w}-{s}',dict(size=size,chests=[(x,y) for _,x,y in T],crystals=X,start=P[0])
if __name__=='__main__':
    L=[(w,s) for w,c in data.STAGES.items() for s in range(1,c+1)]
    with Pool() as p:R=dict(p.map(one,L))
    json.dump(R,open(HERE/'stages.json','w'));print(len(R),R['1-1'])
