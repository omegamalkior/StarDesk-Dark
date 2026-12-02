import struct
class PE:
    def __init__(s,path):
        d=s.d=open(path,'rb').read()
        pe=struct.unpack_from('<I',d,0x3c)[0]; ns=struct.unpack_from('<H',d,pe+6)[0]; so=struct.unpack_from('<H',d,pe+20)[0]
        s.base=struct.unpack_from('<Q',d,pe+24+24)[0]
        s.secs=[]
        for i in range(ns):
            o=pe+24+so+40*i; vs,va,rs,ro=struct.unpack_from('<IIII',d,o+8); s.secs.append((d[o:o+8].rstrip(b'\0').decode(),va,vs,ro,rs))
        imp_rva,imp_sz=struct.unpack_from('<II',d,pe+24+112+8)
        s.imports={}
        o=s.off(imp_rva)
        while True:
            ilt,ts,fc,name,iat=struct.unpack_from('<IIIII',d,o)
            if not name: break
            dll=s.cstr(name)
            i=0
            while True:
                e=struct.unpack_from('<Q',d,s.off(ilt or iat)+8*i)[0]
                if not e: break
                if not e>>63: s.imports[(dll.lower(),s.cstr(e+2))]=iat+8*i
                i+=1
            o+=20
    def off(s,rva):
        for n,va,vs,ro,rs in s.secs:
            if va<=rva<va+max(vs,rs): return rva-va+ro
    def rva(s,off):
        for n,va,vs,ro,rs in s.secs:
            if ro<=off<ro+rs: return off-ro+va
    def sec(s,name): return next(x for x in s.secs if x[0]==name)
    def cstr(s,rva):
        o=s.off(rva); return s.d[o:s.d.index(b'\0',o)].decode('latin1')
    def iat(s,sub):
        return {k:v for k,v in s.imports.items() if sub in k[1]}
