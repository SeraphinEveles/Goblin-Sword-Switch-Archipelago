"""Draws a stage: scenery, objects, see-through fake walls, and the paths of everything that moves."""
from art import *
import math
BG=lst(C['BGND'][0])
TP=None
def tpage(ptr):
    sx,sy,sw,sh,tx,ty,tw,th,bw,bh,t=H.unpack_from(D,ptr)
    im=Image.new('RGBA',(bw,bh));im.paste(tex(t).crop((sx,sy,sx+sw,sy+sh)).resize((tw,th)) if (sw,sh)!=(tw,th) else tex(t).crop((sx,sy,sx+sw,sy+sh)),(tx,ty));return im
TS={}
def tiles(k):
    if k not in TS:
        b=BG[k];im=tpage(u(b+16));w,h,bx,by,cols=[u(b+24+4*j) for j in range(5)]
        fpt,cnt=u(b+44),u(b+48)
        TS[k]=(im,w,h,bx,by,cols,cnt,fpt,{},b)
    return TS[k]
def tile(k,v):
    im,w,h,bx,by,cols,cnt,fpt,cache,b=tiles(k)
    if v not in cache:
        idx=v&0x7ffff
        if idx<cnt: idx=u(b+64+4*idx*fpt)
        x=bx+(idx%cols)*(w+2*bx);y=by+(idx//cols)*(h+2*by)
        t=im.crop((x,y,x+w,y+h))
        if v>>28&1:t=t.transpose(Image.FLIP_LEFT_RIGHT)
        if v>>29&1:t=t.transpose(Image.FLIP_TOP_BOTTOM)
        if v>>30&1:t=t.transpose(Image.ROTATE_270)
        cache[v]=t
    return cache[v]
def rlayers(n):
    r=ROOMP[ROOM.index(n)]
    for off in range(64,120,4):
        q=u(r+off)
        try:
            if 0<u(q)<60 and all(st(u(x)) and u(x+8) in(1,2,3,4) for x in lst(q)):return lst(q)
        except Exception:pass
def inst(n):
    r=ROOMP[ROOM.index(n)]
    for off in range(40,64,4):
        q=u(r+off)
        try:
            if 0<u(q)<5000 and all(0<=i(e+8)<len(OBJ) and u(e+12)>=100000 for e in lst(q)[:20]):return [(OBJ[i(e+8)],i(e),i(e+4),fl(e+20),fl(e+24),i(e+8),e) for e in lst(q)]
        except Exception:pass
OP=lst(C['OBJT'][0])
F={}
def fr(k):
    if k not in F:
        try:F[k]=frames(SPR[k])[0]
        except Exception:F[k]=None
    return F[k]
SKIP=('player','healthbar','camera','torch_light','gem','wallblock','placer','hint')
REDRAWN=('rollingstone','conveyor_','spiketrap','spikemvp','spikerot_platform','switch_platform','vanishplat','riseplat','dropplat')
def backdrop(n,W,Ht):
    """The far layers scroll in the game, so here they are fitted to the height of the stage and dimmed."""
    L=[];col=(24,26,40)
    for x in sorted(rlayers(n),key=lambda x:-i(x+12)):
        if u(x+8)==1 and u(x+32):
            sp=i(x+44);f=fr(sp) if sp>=0 else None
            if f:L.append((f,int(fl(x+20)),u(x+48)))
            else:
                c=u(x+60);col=(c&255,c>>8&255,c>>16&255)
    S=Image.new('RGBA',(W,Ht),col+(255,))
    if len(L)>1 and col==(0,0,0):  # a gap between two far layers would show as a black hole
        g=L[1][0];col=g.crop((0,g.height-4,g.width,g.height-1)).convert('RGB').resize((1,1),Image.BOX).getpixel((0,0))
    if L:
        h=max(f.height+oy for f,oy,_ in L);k=Ht/h;w=math.ceil(W/k)
        B=Image.new('RGBA',(w,h),col+(255,))
        for f,oy,ht in L:
            for px in range(0,w if ht else 1,f.width):B.alpha_composite(f,(px,max(0,oy)))
        S.paste(B.resize((round(w*k),Ht),Image.BILINEAR),(0,0))
    return Image.alpha_composite(S,Image.new('RGBA',(W,Ht),(16,18,32,90)))
def draw(n,hidden=False,objs=True):
    r=ROOMP[ROOM.index(n)];W,Ht=u(r+8),u(r+12);S=backdrop(n,W,Ht)
    for x in sorted(rlayers(n),key=lambda x:-i(x+12)):
        nm,ty,vis=st(u(x)),u(x+8),u(x+32)
        if ty==1 and vis: continue
        elif ty==4 and (vis or hidden):
            k,w,h=i(x+36),u(x+40),u(x+44)
            for c in range(w*h):
                v=u(x+48+4*c)
                if v&0x7ffff: S.alpha_composite(tile(k,v),(c%w*32,c//w*32)) if c%w*32<W and c//w*32<Ht else None
        elif ty==2 and nm=='Instances' and objs:
            for (o,px,py,sx,sy,oi,e) in inst(n):
                if any(t in o for t in SKIP) or any(t in o for t in REDRAWN):continue
                sk=i(OP[oi]+4);v=u(OP[oi]+8)
                if sk<0 or not v or o in('o_treasure','o_crystal'):continue
                if 'crumbling' in o and int(n[2])>=4:sk=601
                f=fr(sk)
                if not f or f.width>400:continue
                s=SP[sk]
                orx,ory=i(s+12+40-0*4),0
                yield_=None
                g=f
                org=ORG(sk)
                fx=org[0];fy=org[1]
                if abs(sx)!=1 or abs(sy)!=1:g=g.resize((max(1,round(g.width*abs(sx))),max(1,round(g.height*abs(sy)))),Image.NEAREST)
                if sx<0:g=g.transpose(Image.FLIP_LEFT_RIGHT);fx=f.width-fx
                if sy<0:g=g.transpose(Image.FLIP_TOP_BOTTOM);fy=f.height-fy
                X,Y=round(px-fx*abs(sx)),round(py-fy*abs(sy))
                rot=fl(e+44) if False else 0
                L=Image.new('RGBA',g.size)
                if X<0 or Y<0:g=g.crop((max(0,-X),max(0,-Y),g.width,g.height));X,Y=max(0,X),max(0,Y)
                if X<W and Y<Ht and g.width and g.height:S.alpha_composite(g,(X,Y))
    # the walls that fade when you walk into them, see-through
    H_=Image.new('RGBA',(W,Ht));n_=0
    for x in rlayers(n):
        if u(x+8)==4 and st(u(x))=='Hidden':
            k,w,h=i(x+36),u(x+40),u(x+44)
            for c in range(w*h):
                v=u(x+48+4*c)
                if v&0x7ffff and c%w*32<W and c//w*32<Ht:H_.alpha_composite(tile(k,v),(c%w*32,c//w*32));n_+=1
    if n_:
        H_.putalpha(H_.getchannel('A').point(lambda a:a*FADE//100));S.alpha_composite(H_)
    platforms(S,n)
    return S
FADE=55
def path(d,a,b,both,col='#ffe14a'):
    """Dashed line between two points, with an arrow at the far end or at both."""
    L=math.dist(a,b)
    if L<8:return
    ux,uy=(b[0]-a[0])/L,(b[1]-a[1])/L
    for w,c in((17,'#14141c'),(9,col)):
        t=0
        while t<L-14:
            e=min(t+20,L-14);x=3 if w==17 else 0
            d.line([(a[0]+ux*(t-x),a[1]+uy*(t-x)),(a[0]+ux*(e+x),a[1]+uy*(e+x))],fill=c,width=w);t+=34
    for (x,y),sg in ([(b,1)]+([(a,-1)] if both else [])):
        for r,c in((29,'#14141c'),(20,col)):
            q=math.atan2(uy*sg,ux*sg);k=(r-20)*.7
            d.polygon([(x+k*math.cos(q),y+k*math.sin(q))]+[(x+k*math.cos(q)+r*1.5*math.cos(q+z),y+k*math.sin(q)+r*1.5*math.sin(q+z)) for z in(math.pi-.55,math.pi+.55)],fill=c)
HP={1:43,2:38,3:37,4:39,5:39,6:44};VP={1:50,2:47,3:45,4:46,5:46,6:46};BP={1:50,2:47,3:45}
def platforms(S,n):
    """The placers only hold a size; the game makes the platform from it when the stage starts."""
    from PIL import ImageDraw
    wd=int(n[2]);d=ImageDraw.Draw(S);put=[];red=[];RED='#ff4a3d'
    m=[x for x in rlayers(n) if u(x+8)==4 and st(u(x))=='Map'][0];mw,mh=u(m+40),u(m+44)
    solid=lambda x,y:not(0<=x<mw*32 and 0<=y<mh*32) or bool(u(m+48+4*(int(y//32)*mw+int(x//32)))&0x7ffff)
    def reach(x,w,y,dy):
        """How far a platform can go before the wall."""
        k=0
        while k<3000 and not any(solid(q,y+dy*(k+32)) for q in(x+8,x+w-8)):k+=32
        return k
    def belt(x,y,w,to):
        N=max(1,round(w/32));g=Image.new('RGBA',(N*32,32))
        for q in range(N):g.paste(fr(SPR.index(('s_platform_belt_' if wd==4 else 's_conveyor_')+('left' if q==0 else 'right' if q==N-1 else 'middle'))),(q*32,0))
        chevrons(g,to);return g
    def chevrons(g,to):
        e=ImageDraw.Draw(g)
        for q in range(24,g.width-8,48):
            pts=[(q-8*to,5),(q+8*to,16),(q-8*to,27)]
            e.line(pts,fill='#14141c',width=13);e.line(pts,fill='#ffe14a',width=7)
    spr=lambda o:fr(i(OP[o]+4))
    def horiz(f,x0,x1,y,at,both):
        cy=y+f.height/2;c=f.width/2;path(d,(x0+c,cy),(x1+c,cy),both);put.append((f,at,y))
    def vert(f,x,y0,y1,at,both):
        cx=x+f.width/2;c=f.height/2;path(d,(cx,y0+c),(cx,y1+c),both);put.append((f,x,at))
    for o,x,y,sx,sy,oi,e in inst(n):
        W,H_=sx*32,sy*32
        if o=='o_automvp_placer':horiz(spr(40),x,x+W-64,y,x,False)
        elif o=='o_rev_automvp_placer':horiz(spr(40),x+W-66,x,y,x+W-66,False)
        elif o in('o_mvp_placer','o_blockplatform_placer') and W>64:
            f=spr(44 if o=='o_blockplatform_placer' else HP[wd]);horiz(f,x,x+W-f.width,y,x+W/2-f.width/2,True)
        elif o in('o_mvp_placer','o_blockplatform_placer','o_crystalmvp_placer'):
            f=spr(42 if o=='o_crystalmvp_placer' else VP[wd] if o=='o_mvp_placer' else BP.get(wd,47));vert(f,x+W/2-32,y-16,y+H_-16,y+H_/2-16,True)
        elif o in('o_mvconveyor_placer','o_rev_mvconveyor_placer'):
            f=spr(48);g=Image.new('RGBA',(round(W),32))
            for q in range(0,round(W),32):g.paste(f,(q,0))
            chevrons(g,-1 if 'rev' in o else 1);vert(g,x,y-16,y+H_-16,y+H_/2-16,True)
        elif o=='o_windplat_placer':vert(spr(66),x+W/2-32,y+H_-16,y-2,y+H_-16,False)
        elif o=='o_movingstone_placer':
            f=spr(49);m=max(0,H_/2-48);c=y+H_/2-48;vert(f,x+W/2-34,c-m,c+m,c,True)
        elif 'chainplat_placer' in o:
            f=spr(56);k=o[2];c=y+H_/2-16+(32 if k=='c' else 0);a={'c':0,'1':32,'2':64,'3':-32,'4':-64}[k]
            for px,dy in((x,a),(x+W-64,-a)):vert(f,px,c+dy-H_/4,c+dy+H_/4,c+dy,True)
        elif 'spear' in o and 'placer' in o:  # slides out of a wall; drawn all the way out
            f=spr(41)
            if 'flip' in o:
                tip=x+50+W/2+(34 if (n,x,y)==('r_4_13',2912,288) else 0);v=round(min(160,tip-x));put.append((f.transpose(Image.FLIP_LEFT_RIGHT).crop((160-v,0,160,16)),tip-v,y));path(d,(x+18,y+8),(tip,y+8),True)
            else:
                put.append((f.crop((0,0,round(min(160,W)),16)),x,y));path(d,(x+W-18,y+8),(x,y+8),True)
        elif 'conveyor_' in o:put.append((belt(x,y,W,-1 if 'reverse' in o else 1),x,y))
        elif 'vanishplat' in o:put.append((fr(261),x,y))
        elif 'riseplat' in o:  # goes up for as long as you stand on it
            f=fr(i(OP[oi]+4));k=reach(x,f.width,y,-1);k=max(0,k-32);vert(f,x,y,y-k,y,False)
        elif 'dropplat' in o:  # sinks while you stand on it
            f=fr(i(OP[oi]+4));k=min(96,reach(x,f.width,y,1));vert(f,x,y,y+k,y,False)
        elif 'spiketrap' in o:  # the same, but nothing to stand on
            f=fr(i(OP[oi]+4));k=reach(x-32,64,y,1);path(d,(x,y),(x,y+max(k,0)+8),False,RED);red.append((f,x-f.width/2,y-f.height/2))
        elif o=='o_spider_placer':
            f=fr(270);t=y+H_/2-64;path(d,(x+W/2,t),(x+W/2,t+H_),True,RED);red.append((f,x+W/2-f.width/2,t+H_/2-f.height/2))
        elif 'rooster_placer' in o:
            f=spr(246);path(d,(x+W/2,y),(x+W/2,y+H_),True,RED);red.append((f,x+W/2-40,y+H_/2-34))
        elif 'spiky_placer' in o:  # crawls all the way around the block
            f=spr(198);X0,Y0,X1,Y1=x-14,y-14,x+round(sx)*32+14,y+round(sy)*32+14
            for a_,b_ in(((X0,Y0),(X1,Y0)),((X1,Y0),(X1,Y1)),((X1,Y1),(X0,Y1)),((X0,Y1),(X0,Y0))):
                L=math.dist(a_,b_);ux,uy=(b_[0]-a_[0])/L,(b_[1]-a_[1])/L
                for w,c in((11,'#14141c'),(6,RED)):
                    t=4
                    while t<L-4:
                        e_=min(t+14,L-4);d.line([(a_[0]+ux*t,a_[1]+uy*t),(a_[0]+ux*e_,a_[1]+uy*e_)],fill=c,width=w);t+=24
            red.append((f if 'flipped' not in o else f.transpose(Image.ROTATE_180),(X0+X1)/2-19,(Y1 if 'flipped' in o else Y0)-18))
        elif 'flamethrower' in o:
            g=frames(SPR[448])[1];ox,oy=ORG(448);bx,by=round(x-3-ox),round(y-61-oy);g=g.crop((max(0,-bx),max(0,-by),g.width,g.height));S.alpha_composite(g,(max(0,bx),max(0,by)));bb_=g.getbbox()
            for w,c in((9,'#14141c'),(5,RED)):d.rounded_rectangle((bx+bb_[0]-4,by+bb_[1]-4,bx+bb_[2]+4,by+bb_[3]+4),8,outline=c,width=w)
        elif o=='o_rollingstone':  # starts rolling when you come past below
            f=fr(i(OP[oi]+4));fx,fy=ORG(i(OP[oi]+4));path(d,(x,y),(x+190,y),False,RED);red.append((f,x-fx,y-fy))
        elif o=='o_spikemvp':  # slams down when you are under it, then climbs back up
            f=fr(336);k=max(0,reach(x-31,62,y,1)-0);vert(f,x-31,y-21,y-21+k,y-21,True) if k>=32 else put.append((f,x-31,y-21))
        elif 'spikerot_platform' in o or o=='o_switch_platform':  # flips over in place
            f=fr(274 if 'spikerot' in o else i(OP[oi]+4))
            if sy<0:f=f.transpose(Image.FLIP_TOP_BOTTOM)
            put.append((f,x-f.width/2,y-f.height/2))
        elif 'axe_' in o and 'block' in o:  # a blade that spins around the block
            f=fr(277 if wd<3 else 486 if wd==3 else 330);R_=f.height/2+4
            for v in range(0,360,20):
                for w,c in((9,'#14141c'),(5,RED)):d.arc((x-R_,y-R_,x+R_,y+R_),v,v+11,fill=c,width=w)
            for g in [f]+([f.transpose(Image.FLIP_TOP_BOTTOM)] if 'double' in o else []):
                bx,by=round(x-g.width/2),round(y-g.height/2)
                if bx>=0 and by>=0:S.alpha_composite(g,(bx,by))
            b=fr(i(OP[oi]+4));S.alpha_composite(b,(max(0,round(x-16)),max(0,round(y-16))))
        elif o=='o_wheel_machine':
            f=spr(69)
            for ax,ay in((0,-60),(60,0),(0,60),(-60,0)):put.append((f,x+ax-23,y+ay-6))
        elif o in('o_saw_placer','o_wallblock_placer'):
            saw=o=='o_saw_placer';f=fr(SPR.index('s_saw')) if saw else fr(671 if wd==6 and W>64 else 339 if wd>=4 else i(OP[147]+4))
            hor=W>64;L=(W if hor else H_)/2;L-=8 if saw else 16 if wd in(4,5) else 32
            cx,cy=x+W/2,y+H_/2;red.append((f,cx-f.width/2,cy-f.height/2));path(d,(cx-L*hor,cy-L*(not hor)),(cx+L*hor,cy+L*(not hor)),True,RED)
    from PIL import ImageFilter
    for f,x,y in put+red:
        ring=(255,74,61,255) if (f,x,y) in red else (255,225,74,255)
        # a bright outline, so the platform itself is easy to find
        g=Image.new('RGBA',(f.width+16,f.height+16));A=Image.new('L',g.size);A.paste(f.getchannel('A').point(lambda v:255*(v>90)),(8,8))
        for r,c in((15,(20,20,28,255)),(11,ring)):g.paste(c,(0,0),A.filter(ImageFilter.MaxFilter(r)))
        g.alpha_composite(f,(8,8));x,y=round(x)-8,round(y)-8
        if x<0 or y<0:g=g.crop((max(0,-x),max(0,-y),g.width,g.height));x,y=max(0,x),max(0,y)
        if x<S.width and y<S.height:S.alpha_composite(g,(x,y))
def ORG(k):
    s=SP[k]
    for off in range(14,22):
        if u(s+4*off)==0xffffffff:return i(s+4*(off-2)),i(s+4*(off-1))
