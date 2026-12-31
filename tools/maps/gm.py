"""Reads the game's data file. Its path comes from the GAME_WIN environment variable."""
import os,struct
D=open(os.environ["GAME_WIN"],'rb').read()
u=lambda o:struct.unpack_from('<I',D,o)[0]
i=lambda o:struct.unpack_from('<i',D,o)[0]
fl=lambda o:struct.unpack_from('<f',D,o)[0]
C={};p=8
while p<len(D):
    s=u(p+4);C[D[p:p+4].decode()]=(p+8,s);p+=8+s
def st(o): return D[o:o+u(o-4)].decode('utf8','replace') if o else None
def lst(o): return [u(o+4+4*k) for k in range(u(o))]
SCR=[(st(u(o)),i(o+4)) for o in lst(C['SCPT'][0])]
OBJ=[st(u(o)) for o in lst(C['OBJT'][0])]
SPR=[st(u(o)) for o in lst(C['SPRT'][0])]
SND=[st(u(o)) for o in lst(C['SOND'][0])]
ROOMP=lst(C['ROOM'][0]); ROOM=[st(u(o)) for o in ROOMP]
CODE=[]
for o in lst(C['CODE'][0]):
    # name,len,locals|args,reladdr,offset
    CODE.append((st(u(o)),u(o+4),o+12+i(o+12),u(o+16)))
STR=[st(o+4) for o in lst(C['STRG'][0])]
