"""Cuts sprites out of the game's texture pages."""
import io,struct
from gm import *
from PIL import Image
o=lst(C['TXTR'][0]);T={}
def tex(n):
    if n not in T:
        p=u(o[n]+8);T[n]=Image.open(io.BytesIO(D[p:p+20_000_000])).convert('RGBA')
    return T[n]
SP=lst(C['SPRT'][0]);H=struct.Struct('<11H')
def frames(name):
    s=SP[SPR.index(name)]
    # -1 marker, version, type(0), playback float, playback type, [sequence?], count, ptrs
    for off in range(14,22):
        if u(s+4*off)==0xffffffff:break
    k=off+5;n=u(s+4*k);W,Ht=u(s+4),u(s+8);out=[]
    for j in range(n):
        q=u(s+4*(k+1+j));sx,sy,sw,sh,tx,ty,tw,th,bw,bh,t=H.unpack_from(D,q)
        im=Image.new('RGBA',(bw,bh));c=tex(t).crop((sx,sy,sx+sw,sy+sh))
        if (sw,sh)!=(tw,th):c=c.resize((tw,th),Image.NEAREST)
        im.paste(c,(tx,ty));out.append(im)
    return out
def sheet(names,path,cell=72,cols=16):
    ims=[(n,j,f) for n in names for j,f in enumerate(frames(n))]
    S=Image.new('RGBA',(cols*cell,(len(ims)+cols-1)//cols*cell),(40,44,60,255))
    from PIL import ImageDraw
    d=ImageDraw.Draw(S)
    for k,(n,j,f) in enumerate(ims):
        f=f.copy();f.thumbnail((cell-4,cell-14),Image.NEAREST);x,y=k%cols*cell,k//cols*cell;S.paste(f,(x+2,y+2),f);d.text((x+2,y+cell-12),str(j),fill='white')
    S.convert('RGB').save(path);print(path,S.size,len(ims))
